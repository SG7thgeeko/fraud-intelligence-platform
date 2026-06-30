import os
import asyncio
import logging
from pathlib import Path
from langchain_community.document_loaders import TextLoader, PyPDFLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from app.platform.config.loader import settings
from app.investigation.rag.vector_store import get_vector_store

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

async def ingest_documents():
    data_dir = Path("data/compliance")
    data_dir.mkdir(parents=True, exist_ok=True)
    
    # Generate some synthetic compliance data if directory is empty
    if not list(data_dir.glob("*.txt")):
        logger.info("Generating synthetic compliance rules...")
        rule1 = data_dir / "aml_rules.txt"
        rule1.write_text("Rule 1: Any transaction over $10,000 must be reported.\nRule 2: Multiple rapid transactions from the same IP to different accounts is highly suspicious.\n")
        
        rule2 = data_dir / "kyc_guidelines.txt"
        rule2.write_text("KYC Guideline: Users must verify their identity using a government ID before withdrawing more than $5,000.\n")
    
    docs = []
    logger.info("Loading documents...")
    for file_path in data_dir.glob("*.*"):
        if file_path.suffix == '.txt':
            loader = TextLoader(str(file_path))
        elif file_path.suffix == '.pdf':
            loader = PyPDFLoader(str(file_path))
        else:
            continue
        docs.extend(loader.load())
        
    if not docs:
        logger.info("No documents found to ingest.")
        return

    logger.info(f"Loaded {len(docs)} documents. Splitting...")
    text_splitter = RecursiveCharacterTextSplitter(chunk_size=500, chunk_overlap=50)
    splits = text_splitter.split_documents(docs)
    
    logger.info(f"Generated {len(splits)} chunks. Ingesting into pgvector...")
    vector_store = get_vector_store()
    
    # We use sync add_documents since async might not be fully supported by all langchain wrappers without avector_store
    vector_store.add_documents(splits)
    logger.info("Ingestion complete.")

if __name__ == "__main__":
    asyncio.run(ingest_documents())

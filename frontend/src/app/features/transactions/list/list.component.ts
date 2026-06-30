import { Component, inject, OnInit } from '@angular/core';
import { CommonModule } from '@angular/common';
import { HttpClient } from '@angular/common/http';
import { RouterModule } from '@angular/router';
import { environment } from '../../../../environments/environment';
import { FormsModule } from '@angular/forms';

@Component({
  selector: 'app-list',
  standalone: true,
  imports: [CommonModule, RouterModule, FormsModule],
  templateUrl: './list.component.html'
})
export class ListComponent implements OnInit {
  private http = inject(HttpClient);
  
  transactions: any[] = [];
  loading = true;
  
  // Filters
  decisionFilter = '';
  statusFilter = '';
  
  ngOnInit() {
    this.fetchTransactions();
  }
  
  fetchTransactions() {
    this.loading = true;
    
    let url = `${environment.apiUrl}/transactions/?limit=50`;
    if (this.decisionFilter) url += `&decision=${this.decisionFilter}`;
    if (this.statusFilter) url += `&status=${this.statusFilter}`;
    
    this.http.get<any[]>(url).subscribe({
      next: (data) => {
        this.transactions = data;
        this.loading = false;
      },
      error: () => {
        this.loading = false;
      }
    });
  }
  
  getRiskClass(decision: string) {
    if (decision === 'APPROVE') return 'badge-low';
    if (decision === 'REVIEW') return 'badge-medium';
    if (decision === 'INVESTIGATE') return 'badge-high';
    return 'badge-medium';
  }
}

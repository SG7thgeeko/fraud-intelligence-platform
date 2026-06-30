import { Component, inject, OnInit } from '@angular/core';
import { CommonModule } from '@angular/common';
import { HttpClient } from '@angular/common/http';
import { ActivatedRoute, RouterModule, Router } from '@angular/router';
import { environment } from '../../../../environments/environment';

@Component({
  selector: 'app-detail',
  standalone: true,
  imports: [CommonModule, RouterModule],
  templateUrl: './detail.component.html'
})
export class DetailComponent implements OnInit {
  private http = inject(HttpClient);
  private route = inject(ActivatedRoute);
  private router = inject(Router);
  
  tx: any = null;
  loading = true;
  
  ngOnInit() {
    this.route.paramMap.subscribe(params => {
      const id = params.get('id');
      if (id) this.fetchTx(id);
    });
  }
  
  fetchTx(id: string) {
    this.loading = true;
    this.http.get<any>(`${environment.apiUrl}/transactions/${id}`).subscribe({
      next: (data) => {
        this.tx = data;
        this.loading = false;
      },
      error: () => {
        this.loading = false;
      }
    });
  }
  
  triggerInvestigation() {
    if (!this.tx) return;
    this.http.post(`${environment.apiUrl}/investigations/trigger?transaction_id=${this.tx.id}`, {}).subscribe({
      next: (res: any) => {
        // Assume response has investigation_id or job_id
        const jobId = res.job_id || res.investigation_id;
        if (jobId) {
          this.router.navigate(['/investigation', jobId]);
        }
      }
    });
  }
}

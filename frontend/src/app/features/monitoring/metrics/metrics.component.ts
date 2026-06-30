import { Component, inject, OnInit } from '@angular/core';
import { CommonModule } from '@angular/common';
import { HttpClient } from '@angular/common/http';
import { environment } from '../../../../environments/environment';

@Component({
  selector: 'app-metrics',
  standalone: true,
  imports: [CommonModule],
  templateUrl: './metrics.component.html'
})
export class MetricsComponent implements OnInit {
  private http = inject(HttpClient);
  
  stats: any = null;
  loading = true;
  
  ngOnInit() {
    this.fetchStats();
  }
  
  fetchStats() {
    this.http.get<any>(`${environment.apiUrl}/monitoring/stats`).subscribe({
      next: (data) => {
        this.stats = data;
        this.loading = false;
      },
      error: () => {
        this.loading = false;
      }
    });
  }
}

import { Component, inject, OnInit } from '@angular/core';
import { CommonModule } from '@angular/common';
import { HttpClient } from '@angular/common/http';
import { environment } from '../../../../environments/environment';
import { MetricCardComponent } from '../../../shared/components/metric-card/metric-card.component';
import { WebsocketService } from '../../../core/services/websocket.service';

@Component({
  selector: 'app-overview',
  standalone: true,
  imports: [CommonModule, MetricCardComponent],
  templateUrl: './overview.component.html'
})
export class OverviewComponent implements OnInit {
  private http = inject(HttpClient);
  private ws = inject(WebsocketService);

  stats: any = null;
  loading = true;

  ngOnInit() {
    this.fetchStats();
    
    // Subscribe to websocket events to refresh stats on progress
    this.ws.messages$.subscribe(msg => {
      if (msg.type === 'investigation.completed' || msg.type === 'transaction.scored') {
        this.fetchStats();
      }
    });
  }

  fetchStats() {
    this.http.get(`${environment.apiUrl}/monitoring/stats`).subscribe({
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

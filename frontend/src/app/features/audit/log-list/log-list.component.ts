import { Component, inject, OnInit } from '@angular/core';
import { CommonModule } from '@angular/common';
import { HttpClient } from '@angular/common/http';
import { RouterModule } from '@angular/router';
import { environment } from '../../../../environments/environment';

@Component({
  selector: 'app-log-list',
  standalone: true,
  imports: [CommonModule, RouterModule],
  templateUrl: './log-list.component.html'
})
export class LogListComponent implements OnInit {
  private http = inject(HttpClient);
  
  entries: any[] = [];
  loading = true;
  page = 1;
  
  ngOnInit() {
    this.fetchAuditLogs();
  }
  
  fetchAuditLogs() {
    this.loading = true;
    this.http.get<any>(`${environment.apiUrl}/audit/?page=${this.page}&page_size=50`).subscribe({
      next: (data) => {
        this.entries = data.entries;
        this.loading = false;
      },
      error: () => {
        this.loading = false;
      }
    });
  }
}

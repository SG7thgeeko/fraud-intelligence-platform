import { Component, inject, OnInit } from '@angular/core';
import { CommonModule } from '@angular/common';
import { HttpClient } from '@angular/common/http';
import { ActivatedRoute, RouterModule, Router } from '@angular/router';
import { FormBuilder, FormGroup, ReactiveFormsModule, Validators } from '@angular/forms';
import { environment } from '../../../../environments/environment';
import { WebsocketService } from '../../../core/services/websocket.service';
import { NotificationService } from '../../../core/services/notification.service';
import { marked } from 'marked';
import DOMPurify from 'dompurify';

@Component({
  selector: 'app-workspace',
  standalone: true,
  imports: [CommonModule, RouterModule, ReactiveFormsModule],
  templateUrl: './workspace.component.html'
})
export class WorkspaceComponent implements OnInit {
  private http = inject(HttpClient);
  private route = inject(ActivatedRoute);
  private router = inject(Router);
  private fb = inject(FormBuilder);
  private ws = inject(WebsocketService);
  private notif = inject(NotificationService);

  inv: any = null;
  loading = true;
  reviewForm: FormGroup;
  progressUpdates: any[] = [];
  reportHtml: string = '';

  constructor() {
    this.reviewForm = this.fb.group({
      decision: ['', Validators.required],
      notes: ['']
    });
  }

  ngOnInit() {
    this.route.paramMap.subscribe(params => {
      const id = params.get('id');
      if (id) {
        this.fetchInvestigation(id);
      }
    });

    this.ws.messages$.subscribe(msg => {
      if (msg.type === 'investigation.progress' && msg.job_id === this.inv?.investigation_id) {
        this.progressUpdates.push(msg);
      } else if (msg.type === 'investigation.completed' && msg.job_id === this.inv?.investigation_id) {
        this.fetchInvestigation(this.inv.investigation_id); // refresh
      }
    });
  }

  fetchInvestigation(id: string) {
    this.loading = true;
    this.http.get<any>(`${environment.apiUrl}/investigations/${id}`).subscribe({
      next: async (data) => {
        this.inv = data;
        
        if (this.inv.final_report && this.inv.final_report.report) {
           const parsed = await marked.parse(this.inv.final_report.report);
           this.reportHtml = DOMPurify.sanitize(parsed);
        } else if (typeof this.inv.final_report === 'string') {
           const parsed = await marked.parse(this.inv.final_report);
           this.reportHtml = DOMPurify.sanitize(parsed);
        } else {
           this.reportHtml = '<p class="text-muted">No report generated yet.</p>';
        }
        
        this.loading = false;
      },
      error: () => {
        this.loading = false;
      }
    });
  }

  submitReview() {
    if (this.reviewForm.invalid || !this.inv) return;

    this.http.post(`${environment.apiUrl}/investigations/${this.inv.investigation_id}/review`, this.reviewForm.value)
      .subscribe({
        next: () => {
          this.notif.success('Review Submitted', 'The investigation review has been submitted.');
          this.fetchInvestigation(this.inv.investigation_id); // Refresh to show completed state
        },
        error: () => {
          this.notif.error('Error', 'Failed to submit review.');
        }
      });
  }
}

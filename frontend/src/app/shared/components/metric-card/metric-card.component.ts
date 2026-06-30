import { Component, Input } from '@angular/core';
import { CommonModule } from '@angular/common';

@Component({
  selector: 'app-metric-card',
  standalone: true,
  imports: [CommonModule],
  template: `
    <div class="card flex flex-col gap-1">
      <div class="text-sm font-medium text-[hsl(var(--muted-foreground))]">{{ title }}</div>
      <div class="text-2xl font-bold">{{ value }}</div>
      <div *ngIf="description" class="text-xs text-[hsl(var(--muted-foreground))] mt-1">
        {{ description }}
      </div>
    </div>
  `
})
export class MetricCardComponent {
  @Input() title: string = '';
  @Input() value: string | number = '';
  @Input() description?: string;
}

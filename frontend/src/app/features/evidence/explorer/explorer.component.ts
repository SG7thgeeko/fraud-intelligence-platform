import { Component } from '@angular/core';
import { CommonModule } from '@angular/common';

@Component({
  selector: 'app-explorer',
  standalone: true,
  imports: [CommonModule],
  templateUrl: './explorer.component.html'
})
export class ExplorerComponent {
  sources = [
    { type: 'PDF', name: 'rbi_kyc_guidelines.pdf', status: 'Indexed' },
    { type: 'PDF', name: 'fatf_recommendations.pdf', status: 'Indexed' },
    { type: 'TXT', name: 'pci_dss_summary.txt', status: 'Indexed' }
  ];
}

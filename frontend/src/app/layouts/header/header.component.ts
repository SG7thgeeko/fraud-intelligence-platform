import { Component, inject, OnInit } from '@angular/core';
import { CommonModule } from '@angular/common';
import { AuthService } from '../../../core/services/auth.service';
import { WebsocketService } from '../../../core/services/websocket.service';

@Component({
  selector: 'app-header',
  standalone: true,
  imports: [CommonModule],
  templateUrl: './header.component.html',
  styleUrls: ['./header.component.css']
})
export class HeaderComponent implements OnInit {
  authService = inject(AuthService);
  wsService = inject(WebsocketService);
  
  isConnected = false;
  
  ngOnInit() {
    this.wsService.connect();
    this.wsService.connectionStatus$.subscribe(status => {
      this.isConnected = status;
    });
  }
  
  logout() {
    this.wsService.disconnect();
    this.authService.logout();
  }
}

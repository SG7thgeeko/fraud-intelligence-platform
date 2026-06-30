import { Injectable } from '@angular/core';
import { Subject, Observable } from 'rxjs';
import { environment } from '../../../environments/environment';
import { AuthService } from './auth.service';

export interface WebSocketMessage {
  type: string;
  data?: any;
  [key: string]: any;
}

@Injectable({
  providedIn: 'root'
})
export class WebsocketService {
  private socket: WebSocket | null = null;
  private messageSubject = new Subject<WebSocketMessage>();
  public messages$ = this.messageSubject.asObservable();
  
  private connectionStatusSubject = new Subject<boolean>();
  public connectionStatus$ = this.connectionStatusSubject.asObservable();
  
  private reconnectInterval = 5000;
  private shouldReconnect = false;

  constructor(private authService: AuthService) {}

  public connect(): void {
    if (this.socket && (this.socket.readyState === WebSocket.OPEN || this.socket.readyState === WebSocket.CONNECTING)) {
      return;
    }

    const user = this.authService.currentUserValue;
    if (!user) return;

    this.shouldReconnect = true;
    const clientId = user.id;
    const role = user.role;
    const wsUrl = `${environment.wsUrl}/${clientId}?role=${role}`;

    this.socket = new WebSocket(wsUrl);

    this.socket.onopen = () => {
      console.log('[WebSocket] Connected');
      this.connectionStatusSubject.next(true);
      // Start ping heartbeat
      setInterval(() => this.ping(), 30000);
    };

    this.socket.onmessage = (event) => {
      try {
        const message = JSON.parse(event.data);
        this.messageSubject.next(message);
      } catch (e) {
        console.error('[WebSocket] Failed to parse message', event.data);
      }
    };

    this.socket.onclose = () => {
      console.log('[WebSocket] Disconnected');
      this.connectionStatusSubject.next(false);
      this.socket = null;
      if (this.shouldReconnect) {
        setTimeout(() => this.connect(), this.reconnectInterval);
      }
    };

    this.socket.onerror = (error) => {
      console.error('[WebSocket] Error', error);
      this.socket?.close();
    };
  }

  public disconnect(): void {
    this.shouldReconnect = false;
    if (this.socket) {
      this.socket.close();
      this.socket = null;
    }
  }

  public sendMessage(message: any): void {
    if (this.socket && this.socket.readyState === WebSocket.OPEN) {
      this.socket.send(JSON.stringify(message));
    }
  }

  private ping(): void {
    this.sendMessage({ type: 'ping' });
  }
}

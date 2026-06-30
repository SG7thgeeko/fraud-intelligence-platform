import { Injectable } from '@angular/core';
import { Subject, Observable } from 'rxjs';

export interface ToastNotification {
  id: string;
  type: 'success' | 'error' | 'warning' | 'info';
  title: string;
  message: string;
  duration?: number;
}

@Injectable({
  providedIn: 'root'
})
export class NotificationService {
  private toastSubject = new Subject<ToastNotification>();
  public toasts$ = this.toastSubject.asObservable();

  show(notification: Omit<ToastNotification, 'id'>) {
    this.toastSubject.next({
      ...notification,
      id: Math.random().toString(36).substring(2, 9),
      duration: notification.duration || 5000
    });
  }

  success(title: string, message: string) {
    this.show({ type: 'success', title, message });
  }

  error(title: string, message: string) {
    this.show({ type: 'error', title, message, duration: 7000 });
  }

  warning(title: string, message: string) {
    this.show({ type: 'warning', title, message });
  }

  info(title: string, message: string) {
    this.show({ type: 'info', title, message });
  }
}

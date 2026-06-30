import { Pipe, PipeTransform } from '@angular/core';

@Pipe({
  name: 'maskPii',
  standalone: true
})
export class MaskPiiPipe implements PipeTransform {
  transform(value: string | null | undefined, type: 'email' | 'phone' | 'card' | 'generic' = 'generic'): string {
    if (!value) return '';

    switch (type) {
      case 'email':
        const [localPart, domain] = value.split('@');
        if (!domain) return value;
        return `${localPart.charAt(0)}***@${domain}`;
      case 'phone':
        if (value.length < 4) return value;
        return `***-***-${value.slice(-4)}`;
      case 'card':
        if (value.length < 4) return value;
        return `****-****-****-${value.slice(-4)}`;
      default:
        if (value.length <= 2) return value;
        return `${value.charAt(0)}${'*'.repeat(value.length - 2)}${value.charAt(value.length - 1)}`;
    }
  }
}

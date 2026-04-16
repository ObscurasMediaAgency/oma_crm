import { Injectable, signal } from '@angular/core';

@Injectable({ providedIn: 'root' })
export class ThemeService {
  isDark = signal(false);

  constructor() {
    const saved = localStorage.getItem('oma-crm-dark-mode');
    if (saved === 'true') {
      this.isDark.set(true);
      document.body.classList.add('dark-theme');
    }
  }

  toggleDarkMode() {
    const newVal = !this.isDark();
    this.isDark.set(newVal);
    localStorage.setItem('oma-crm-dark-mode', String(newVal));

    if (newVal) {
      document.body.classList.add('dark-theme');
    } else {
      document.body.classList.remove('dark-theme');
    }
  }
}

import { ThemeService } from './theme.service';

describe('ThemeService', () => {
  let service: ThemeService;

  beforeEach(() => {
    localStorage.clear();
    document.body.classList.remove('dark-theme');
    service = new ThemeService();
  });

  it('should start with light mode by default', () => {
    expect(service.isDark()).toBe(false);
    expect(document.body.classList.contains('dark-theme')).toBe(false);
  });

  it('should toggle to dark mode', () => {
    service.toggleDarkMode();
    expect(service.isDark()).toBe(true);
    expect(document.body.classList.contains('dark-theme')).toBe(true);
    expect(localStorage.getItem('oma-crm-dark-mode')).toBe('true');
  });

  it('should toggle back to light mode', () => {
    service.toggleDarkMode();
    service.toggleDarkMode();
    expect(service.isDark()).toBe(false);
    expect(document.body.classList.contains('dark-theme')).toBe(false);
    expect(localStorage.getItem('oma-crm-dark-mode')).toBe('false');
  });

  it('should restore dark mode from localStorage', () => {
    localStorage.setItem('oma-crm-dark-mode', 'true');
    const restored = new ThemeService();
    expect(restored.isDark()).toBe(true);
    expect(document.body.classList.contains('dark-theme')).toBe(true);
  });
});

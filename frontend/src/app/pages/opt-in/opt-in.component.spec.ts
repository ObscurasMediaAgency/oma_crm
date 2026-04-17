import { of, throwError } from 'rxjs';
import { OptInComponent } from './opt-in.component';

describe('OptInComponent', () => {
  let component: OptInComponent;
  let lmServiceSpy: Record<string, ReturnType<typeof vi.fn>>;
  let routeSpy: { snapshot: { paramMap: { get: ReturnType<typeof vi.fn> }; data: Record<string, string> } };

  beforeEach(() => {
    lmServiceSpy = {
      confirmOptIn: vi.fn().mockReturnValue(of({ success: true, firmenname: 'Test GmbH' })),
      denyOptIn: vi.fn().mockReturnValue(of({ success: true, firmenname: 'Test GmbH' })),
    };

    routeSpy = {
      snapshot: {
        paramMap: { get: vi.fn().mockReturnValue('abc123token') },
        data: { action: 'bestaetigen' },
      },
    };

    component = new OptInComponent(routeSpy as any, lmServiceSpy as any);
  });

  it('should be created', () => {
    expect(component).toBeTruthy();
    expect(component.loading).toBe(true);
  });

  // ── Bestätigen ──

  it('ngOnInit should call confirmOptIn for bestaetigen action', () => {
    component.ngOnInit();
    expect(lmServiceSpy.confirmOptIn).toHaveBeenCalledWith('abc123token');
    expect(component.loading).toBe(false);
    expect(component.result?.success).toBe(true);
    expect(component.result?.firmenname).toBe('Test GmbH');
    expect(component.action).toBe('bestaetigen');
  });

  // ── Ablehnen ──

  it('ngOnInit should call denyOptIn for ablehnen action', () => {
    routeSpy.snapshot.data['action'] = 'ablehnen';
    component = new OptInComponent(routeSpy as any, lmServiceSpy as any);
    component.ngOnInit();
    expect(lmServiceSpy.denyOptIn).toHaveBeenCalledWith('abc123token');
    expect(component.loading).toBe(false);
    expect(component.result?.success).toBe(true);
    expect(component.action).toBe('ablehnen');
  });

  // ── Kein Token ──

  it('ngOnInit should not call API when no token', () => {
    routeSpy.snapshot.paramMap.get.mockReturnValue('');
    component = new OptInComponent(routeSpy as any, lmServiceSpy as any);
    component.ngOnInit();
    expect(lmServiceSpy.confirmOptIn).not.toHaveBeenCalled();
    expect(lmServiceSpy.denyOptIn).not.toHaveBeenCalled();
    expect(component.loading).toBe(false);
    expect(component.result).toBeNull();
  });

  // ── API-Fehler ──

  it('ngOnInit should set result to null on API error', () => {
    lmServiceSpy.confirmOptIn.mockReturnValue(throwError(() => new Error('Network error')));
    component.ngOnInit();
    expect(component.loading).toBe(false);
    expect(component.result).toBeNull();
  });

  // ── Fehlerhafte Antwort (success=false) ──

  it('ngOnInit should handle unsuccessful result', () => {
    lmServiceSpy.confirmOptIn.mockReturnValue(of({ success: false, error: 'Token abgelaufen' }));
    component.ngOnInit();
    expect(component.loading).toBe(false);
    expect(component.result?.success).toBe(false);
    expect(component.result?.error).toBe('Token abgelaufen');
  });
});

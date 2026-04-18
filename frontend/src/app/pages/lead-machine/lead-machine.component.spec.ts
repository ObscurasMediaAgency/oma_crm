import { of, Subject, throwError } from 'rxjs';
import { LeadMachineComponent } from './lead-machine.component';

describe('LeadMachineComponent', () => {
  let component: LeadMachineComponent;
  let lmServiceSpy: Record<string, ReturnType<typeof vi.fn>>;
  let emailVorlageServiceSpy: Record<string, ReturnType<typeof vi.fn>>;
  let snackBarSpy: Record<string, ReturnType<typeof vi.fn>>;

  const mockStats = {
    jobs_gesamt: 5, jobs_laufend: 1, jobs_abgeschlossen: 3, jobs_fehlgeschlagen: 1,
    leads_gecrawlt: 120, duplikate_gesamt: 15,
    opt_in_pending: 10, opt_in_confirmed: 8, opt_in_denied: 2, opt_in_expired: 0,
    opt_in_rate: 0.8,
  };

  const mockJob = {
    id: 1, branche: 'friseur', region: 'Berlin', radius_km: 10,
    status: 'AUSSTEHEND', gefundene_firmen: 0, neue_leads: 0, duplikate: 0,
    fehler_details: '', auto_enrich: true, auto_outreach: false,
    email_vorlage: null, erstellt_von: 1, erstellt_von_name: 'Admin',
    gestartet_am: null, abgeschlossen_am: null, erstellt_am: '2026-04-17T10:00:00Z',
  };

  const mockSchedule = {
    id: 1, name: 'Weekly Friseur', branche: 'friseur', region: 'Berlin',
    radius_km: 10, intervall: 'WOECHENTLICH' as const, auto_enrich: true,
    auto_outreach: false, email_vorlage: null, aktiv: true,
    letzter_lauf: null, naechster_lauf: '2026-04-20T08:00:00Z',
    erstellt_von: 1, erstellt_von_name: 'Admin', erstellt_am: '2026-04-17T10:00:00Z',
  };

  beforeEach(() => {
    lmServiceSpy = {
      getQuellen: vi.fn().mockReturnValue(of([{ key: 'GELBE_SEITEN', label: 'Gelbe Seiten' }, { key: 'OSM', label: 'Osm' }])),
      getBranchen: vi.fn().mockReturnValue(of([{ key: 'friseur', label: 'Friseur', tags: 'shop=hairdresser' }])),
      getStatistik: vi.fn().mockReturnValue(of(mockStats)),
      getCrawlJobs: vi.fn().mockReturnValue(of([mockJob])),
      getCrawlSchedules: vi.fn().mockReturnValue(of([mockSchedule])),
      schnellCrawl: vi.fn().mockReturnValue(of(mockJob)),
      startenCrawlJob: vi.fn().mockReturnValue(of({ status: 'gestartet', job_id: 1 })),
      deleteCrawlJob: vi.fn().mockReturnValue(of(undefined)),
      createCrawlSchedule: vi.fn().mockReturnValue(of(mockSchedule)),
      toggleCrawlSchedule: vi.fn().mockReturnValue(of({ ...mockSchedule, aktiv: false })),
      deleteCrawlSchedule: vi.fn().mockReturnValue(of(undefined)),
    };

    emailVorlageServiceSpy = {
      list: vi.fn().mockReturnValue(of({ results: [{ id: 1, name: 'Erst-Kontakt', betreff: 'Hallo' }] })),
    };

    snackBarSpy = {
      open: vi.fn(),
    };

    component = new LeadMachineComponent(
      lmServiceSpy as any,
      emailVorlageServiceSpy as any,
      snackBarSpy as any,
    );
  });

  afterEach(() => {
    component.ngOnDestroy();
  });

  it('should be created', () => {
    expect(component).toBeTruthy();
  });

  // ── Init ──

  it('ngOnInit should load branchen, vorlagen, and data', () => {
    component.ngOnInit();
    expect(lmServiceSpy.getBranchen).toHaveBeenCalled();
    expect(emailVorlageServiceSpy.list).toHaveBeenCalled();
    expect(lmServiceSpy.getStatistik).toHaveBeenCalled();
    expect(lmServiceSpy.getCrawlJobs).toHaveBeenCalled();
    expect(lmServiceSpy.getCrawlSchedules).toHaveBeenCalled();
  });

  it('ngOnInit should populate component state', () => {
    component.ngOnInit();
    expect(component.branchen.length).toBe(1);
    expect(component.stats).toEqual(mockStats);
    expect(component.jobs.length).toBe(1);
    expect(component.schedules.length).toBe(1);
    expect(component.vorlagen.length).toBe(1);
  });

  // ── startCrawl ──

  it('startCrawl should call schnellCrawl and show snackbar', () => {
    component.newJob = { branche: 'friseur', region: 'Berlin', radius_km: 10, auto_enrich: true, auto_outreach: false, email_vorlage: null };
    component.startCrawl();
    expect(lmServiceSpy.schnellCrawl).toHaveBeenCalledWith(component.newJob);
    expect(snackBarSpy.open).toHaveBeenCalled();
    expect(component.crawlRunning).toBe(false);
  });

  it('startCrawl should set crawlRunning to false on error', () => {
    lmServiceSpy.schnellCrawl.mockReturnValue(throwError(() => new Error('fail')));
    component.startCrawl();
    expect(component.crawlRunning).toBe(false);
    expect(snackBarSpy.open).toHaveBeenCalledWith('Fehler beim Starten des Crawls.', 'OK', { duration: 3000 });
  });

  // ── starteJob ──

  it('starteJob should call startenCrawlJob and reload data', () => {
    component.starteJob(mockJob as any);
    expect(lmServiceSpy.startenCrawlJob).toHaveBeenCalledWith(1);
    expect(snackBarSpy.open).toHaveBeenCalled();
  });

  it('starteJob should show error on failure', () => {
    lmServiceSpy.startenCrawlJob.mockReturnValue(throwError(() => new Error('fail')));
    component.starteJob(mockJob as any);
    expect(snackBarSpy.open).toHaveBeenCalledWith('Fehler beim Starten.', 'OK', { duration: 3000 });
  });

  // ── deleteJob ──

  it('deleteJob should call deleteCrawlJob and show snackbar', () => {
    component.deleteJob(mockJob as any);
    expect(lmServiceSpy.deleteCrawlJob).toHaveBeenCalledWith(1);
    expect(snackBarSpy.open).toHaveBeenCalledWith('Job gelöscht.', 'OK', { duration: 2000 });
  });

  // ── createSchedule ──

  it('createSchedule should call createCrawlSchedule and reset form', () => {
    component.newSchedule = { name: 'Test', branche: 'friseur', region: 'Berlin', radius_km: 10, intervall: 'WOECHENTLICH', auto_enrich: true, auto_outreach: false };
    component.createSchedule();
    expect(lmServiceSpy.createCrawlSchedule).toHaveBeenCalled();
    expect(snackBarSpy.open).toHaveBeenCalledWith('Zeitplan erstellt.', 'OK', { duration: 3000 });
    expect(component.newSchedule.name).toBe('');
  });

  it('createSchedule should show error on failure', () => {
    lmServiceSpy.createCrawlSchedule.mockReturnValue(throwError(() => new Error('fail')));
    component.createSchedule();
    expect(snackBarSpy.open).toHaveBeenCalledWith('Fehler beim Erstellen.', 'OK', { duration: 3000 });
  });

  // ── toggleSchedule ──

  it('toggleSchedule should call toggleCrawlSchedule and show snackbar', () => {
    component.toggleSchedule(mockSchedule as any);
    expect(lmServiceSpy.toggleCrawlSchedule).toHaveBeenCalledWith(1);
    expect(snackBarSpy.open).toHaveBeenCalled();
  });

  // ── deleteSchedule ──

  it('deleteSchedule should call deleteCrawlSchedule', () => {
    component.deleteSchedule(mockSchedule as any);
    expect(lmServiceSpy.deleteCrawlSchedule).toHaveBeenCalledWith(1);
    expect(snackBarSpy.open).toHaveBeenCalledWith('Zeitplan gelöscht.', 'OK', { duration: 2000 });
  });

  // ── getStatusIcon ──

  it('getStatusIcon should return correct icons', () => {
    expect(component.getStatusIcon('AUSSTEHEND')).toBe('schedule');
    expect(component.getStatusIcon('LAEUFT')).toBe('sync');
    expect(component.getStatusIcon('ABGESCHLOSSEN')).toBe('check_circle');
    expect(component.getStatusIcon('FEHLGESCHLAGEN')).toBe('error');
    expect(component.getStatusIcon('UNKNOWN')).toBe('help');
  });
});

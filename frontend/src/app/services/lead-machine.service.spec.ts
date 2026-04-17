import { of } from 'rxjs';
import { LeadMachineService } from './lead-machine.service';

describe('LeadMachineService', () => {
  let service: LeadMachineService;
  let httpSpy: {
    get: ReturnType<typeof vi.fn>;
    post: ReturnType<typeof vi.fn>;
    patch: ReturnType<typeof vi.fn>;
    delete: ReturnType<typeof vi.fn>;
  };

  const baseUrl = 'http://localhost:8000/api/v1';

  beforeEach(() => {
    httpSpy = { get: vi.fn(), post: vi.fn(), patch: vi.fn(), delete: vi.fn() };
    service = new LeadMachineService(httpSpy as any);
  });

  it('should be created', () => {
    expect(service).toBeTruthy();
  });

  // ── Crawl Jobs ──

  it('getCrawlJobs should call GET crawl-jobs', () => {
    httpSpy.get.mockReturnValue(of([]));
    service.getCrawlJobs().subscribe();
    expect(httpSpy.get).toHaveBeenCalledWith(`${baseUrl}/crawl-jobs/`);
  });

  it('getCrawlJob should call GET crawl-jobs/:id', () => {
    httpSpy.get.mockReturnValue(of({ id: 5 }));
    service.getCrawlJob(5).subscribe(result => {
      expect(result.id).toBe(5);
    });
    expect(httpSpy.get).toHaveBeenCalledWith(`${baseUrl}/crawl-jobs/5/`);
  });

  it('createCrawlJob should POST to crawl-jobs', () => {
    const data = { branche: 'friseur', region: 'Berlin', radius_km: 10 };
    httpSpy.post.mockReturnValue(of({ id: 1, ...data }));
    service.createCrawlJob(data).subscribe();
    expect(httpSpy.post).toHaveBeenCalledWith(`${baseUrl}/crawl-jobs/`, data);
  });

  it('deleteCrawlJob should DELETE crawl-jobs/:id', () => {
    httpSpy.delete.mockReturnValue(of(undefined));
    service.deleteCrawlJob(3).subscribe();
    expect(httpSpy.delete).toHaveBeenCalledWith(`${baseUrl}/crawl-jobs/3/`);
  });

  it('startenCrawlJob should POST to starten action', () => {
    httpSpy.post.mockReturnValue(of({ status: 'gestartet', job_id: 7 }));
    service.startenCrawlJob(7).subscribe(res => {
      expect(res.status).toBe('gestartet');
    });
    expect(httpSpy.post).toHaveBeenCalledWith(
      `${baseUrl}/crawl-jobs/7/starten/`,
      {},
    );
  });

  it('schnellCrawl should POST to schnell-crawl action', () => {
    const data = { branche: 'hotel', region: 'Hamburg', radius_km: 20 };
    httpSpy.post.mockReturnValue(of({ id: 2, ...data }));
    service.schnellCrawl(data).subscribe();
    expect(httpSpy.post).toHaveBeenCalledWith(`${baseUrl}/crawl-jobs/schnell-crawl/`, data);
  });

  it('getBranchen should call GET branchen action', () => {
    httpSpy.get.mockReturnValue(of([{ key: 'friseur', label: 'Friseur', tags: 'shop=hairdresser' }]));
    service.getBranchen().subscribe(res => {
      expect(res.length).toBe(1);
      expect(res[0].key).toBe('friseur');
    });
    expect(httpSpy.get).toHaveBeenCalledWith(`${baseUrl}/crawl-jobs/branchen/`);
  });

  it('getStatistik should call GET statistik action', () => {
    const stats = { jobs_gesamt: 10, leads_gecrawlt: 50, opt_in_rate: 0.42 };
    httpSpy.get.mockReturnValue(of(stats));
    service.getStatistik().subscribe(res => {
      expect(res.jobs_gesamt).toBe(10);
    });
    expect(httpSpy.get).toHaveBeenCalledWith(`${baseUrl}/crawl-jobs/statistik/`);
  });

  // ── Crawl Schedules ──

  it('getCrawlSchedules should call GET crawl-schedules', () => {
    httpSpy.get.mockReturnValue(of([]));
    service.getCrawlSchedules().subscribe();
    expect(httpSpy.get).toHaveBeenCalledWith(`${baseUrl}/crawl-schedules/`);
  });

  it('createCrawlSchedule should POST to crawl-schedules', () => {
    const data = { name: 'Weekly Friseur', branche: 'friseur', region: 'Berlin', intervall: 'WOECHENTLICH' as const };
    httpSpy.post.mockReturnValue(of({ id: 1, ...data }));
    service.createCrawlSchedule(data).subscribe();
    expect(httpSpy.post).toHaveBeenCalledWith(`${baseUrl}/crawl-schedules/`, data);
  });

  it('updateCrawlSchedule should PATCH crawl-schedules/:id', () => {
    httpSpy.patch.mockReturnValue(of({ id: 2, aktiv: false }));
    service.updateCrawlSchedule(2, { aktiv: false }).subscribe();
    expect(httpSpy.patch).toHaveBeenCalledWith(`${baseUrl}/crawl-schedules/2/`, { aktiv: false });
  });

  it('deleteCrawlSchedule should DELETE crawl-schedules/:id', () => {
    httpSpy.delete.mockReturnValue(of(undefined));
    service.deleteCrawlSchedule(4).subscribe();
    expect(httpSpy.delete).toHaveBeenCalledWith(`${baseUrl}/crawl-schedules/4/`);
  });

  it('toggleCrawlSchedule should POST to toggle action', () => {
    httpSpy.post.mockReturnValue(of({ id: 1, aktiv: true }));
    service.toggleCrawlSchedule(1).subscribe(res => {
      expect(res.aktiv).toBe(true);
    });
    expect(httpSpy.post).toHaveBeenCalledWith(`${baseUrl}/crawl-schedules/1/toggle/`, {});
  });

  // ── Opt-In ──

  it('confirmOptIn should call GET opt-in/bestaetigen/:token', () => {
    httpSpy.get.mockReturnValue(of({ success: true, firmenname: 'Test GmbH' }));
    service.confirmOptIn('abc123token').subscribe(res => {
      expect(res.success).toBe(true);
      expect(res.firmenname).toBe('Test GmbH');
    });
    expect(httpSpy.get).toHaveBeenCalledWith(`${baseUrl}/opt-in/bestaetigen/abc123token/`);
  });

  it('denyOptIn should call GET opt-in/ablehnen/:token', () => {
    httpSpy.get.mockReturnValue(of({ success: true, firmenname: 'Test AG' }));
    service.denyOptIn('xyz789token').subscribe(res => {
      expect(res.success).toBe(true);
    });
    expect(httpSpy.get).toHaveBeenCalledWith(`${baseUrl}/opt-in/ablehnen/xyz789token/`);
  });
});

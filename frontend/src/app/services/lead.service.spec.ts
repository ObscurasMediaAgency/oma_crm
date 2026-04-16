import { HttpClient, HttpParams } from '@angular/common/http';
import { of } from 'rxjs';
import { LeadService } from './lead.service';
import { LoggingService } from './logging.service';

describe('LeadService', () => {
  let service: LeadService;
  let httpSpy: { get: ReturnType<typeof vi.fn>; post: ReturnType<typeof vi.fn>; patch: ReturnType<typeof vi.fn>; delete: ReturnType<typeof vi.fn> };
  let loggerSpy: { info: ReturnType<typeof vi.fn>; error: ReturnType<typeof vi.fn> };

  beforeEach(() => {
    httpSpy = { get: vi.fn(), post: vi.fn(), patch: vi.fn(), delete: vi.fn() };
    loggerSpy = { info: vi.fn(), error: vi.fn() };
    service = new LeadService(httpSpy as any, loggerSpy as any);
  });

  it('should be created', () => {
    expect(service).toBeTruthy();
  });

  it('getLead should call http.get', () => {
    httpSpy.get.mockReturnValue(of({ id: 1 }));
    service.getLead(1).subscribe(result => {
      expect(result).toEqual({ id: 1 });
    });
    expect(httpSpy.get).toHaveBeenCalledWith('http://localhost:8000/api/v1/leads/1/');
  });

  it('createLead should call http.post and log', () => {
    httpSpy.post.mockReturnValue(of({ id: 1, firmenname: 'Neu' }));
    service.createLead({ firmenname: 'Neu' }).subscribe();
    expect(httpSpy.post).toHaveBeenCalledWith('http://localhost:8000/api/v1/leads/', { firmenname: 'Neu' });
    expect(loggerSpy.info).toHaveBeenCalled();
  });

  it('updateLead should call http.patch', () => {
    httpSpy.patch.mockReturnValue(of({ id: 1, firmenname: 'Updated' }));
    service.updateLead(1, { firmenname: 'Updated' }).subscribe();
    expect(httpSpy.patch).toHaveBeenCalledWith('http://localhost:8000/api/v1/leads/1/', { firmenname: 'Updated' });
  });

  it('deleteLead should call http.delete and log', () => {
    httpSpy.delete.mockReturnValue(of(null));
    service.deleteLead(1).subscribe();
    expect(httpSpy.delete).toHaveBeenCalledWith('http://localhost:8000/api/v1/leads/1/');
    expect(loggerSpy.info).toHaveBeenCalled();
  });

  it('getStats should call stats endpoint', () => {
    httpSpy.get.mockReturnValue(of({ total: 10 }));
    service.getStats().subscribe(result => {
      expect(result).toEqual({ total: 10 });
    });
    expect(httpSpy.get).toHaveBeenCalledWith('http://localhost:8000/api/v1/leads/stats/');
  });

  it('checkDuplicates should POST with params', () => {
    httpSpy.post.mockReturnValue(of({ duplicates: [] }));
    service.checkDuplicates('Firma', 'https://example.com', 5).subscribe();
    expect(httpSpy.post).toHaveBeenCalledWith(
      'http://localhost:8000/api/v1/leads/check-duplicates/',
      { firmenname: 'Firma', website: 'https://example.com', exclude_id: 5 }
    );
  });

  it('importCsv should POST FormData', () => {
    httpSpy.post.mockReturnValue(of({ created: 1, total_errors: 0, errors: [] }));
    const file = new File(['data'], 'test.csv', { type: 'text/csv' });
    service.importCsv(file).subscribe();
    expect(httpSpy.post).toHaveBeenCalled();
    const [url, body] = httpSpy.post.mock.calls[0];
    expect(url).toBe('http://localhost:8000/api/v1/leads/import-csv/');
    expect(body instanceof FormData).toBe(true);
  });

  it('bulkDelete should POST ids', () => {
    httpSpy.post.mockReturnValue(of({ deleted: 3 }));
    service.bulkDelete([1, 2, 3]).subscribe();
    expect(httpSpy.post).toHaveBeenCalledWith(
      'http://localhost:8000/api/v1/leads/bulk-delete/',
      { ids: [1, 2, 3] }
    );
  });

  it('bulkUpdate should POST ids and updates', () => {
    httpSpy.post.mockReturnValue(of({ updated: 2 }));
    service.bulkUpdate([1, 2], { potenzial: 'hoch' }).subscribe();
    expect(httpSpy.post).toHaveBeenCalledWith(
      'http://localhost:8000/api/v1/leads/bulk-update/',
      { ids: [1, 2], updates: { potenzial: 'hoch' } }
    );
  });

  it('addKommentar should POST', () => {
    httpSpy.post.mockReturnValue(of({ id: 1, lead: 5, text: 'Hallo' }));
    service.addKommentar(5, 'Hallo').subscribe();
    expect(httpSpy.post).toHaveBeenCalledWith(
      'http://localhost:8000/api/v1/kommentare/',
      { lead: 5, text: 'Hallo' }
    );
  });

  it('deleteKommentar should DELETE', () => {
    httpSpy.delete.mockReturnValue(of(null));
    service.deleteKommentar(1).subscribe();
    expect(httpSpy.delete).toHaveBeenCalledWith('http://localhost:8000/api/v1/kommentare/1/');
  });

  // --- Phase 3 Tests ---
  it('setStage should POST stage', () => {
    httpSpy.post.mockReturnValue(of({ id: 1, pipeline_stage: 'KONTAKTIERT' }));
    service.setStage(1, 'KONTAKTIERT').subscribe();
    expect(httpSpy.post).toHaveBeenCalledWith(
      'http://localhost:8000/api/v1/leads/1/set-stage/',
      { stage: 'KONTAKTIERT' }
    );
  });

  it('assignLead should POST user_id', () => {
    httpSpy.post.mockReturnValue(of({ id: 1, zugewiesen_an: 5 }));
    service.assignLead(1, 5).subscribe();
    expect(httpSpy.post).toHaveBeenCalledWith(
      'http://localhost:8000/api/v1/leads/1/assign/',
      { user_id: 5 }
    );
  });

  it('assignLead without user should POST empty', () => {
    httpSpy.post.mockReturnValue(of({ id: 1, zugewiesen_an: null }));
    service.assignLead(1).subscribe();
    expect(httpSpy.post).toHaveBeenCalledWith(
      'http://localhost:8000/api/v1/leads/1/assign/', {}
    );
  });

  it('getPipelineSummary should GET', () => {
    httpSpy.get.mockReturnValue(of({ RECHERCHIERT: 5 }));
    service.getPipelineSummary().subscribe(result => {
      expect(result).toEqual({ RECHERCHIERT: 5 });
    });
    expect(httpSpy.get).toHaveBeenCalledWith('http://localhost:8000/api/v1/leads/pipeline-summary/');
  });

  it('getAktivitaeten should GET', () => {
    httpSpy.get.mockReturnValue(of([]));
    service.getAktivitaeten(1).subscribe();
    expect(httpSpy.get).toHaveBeenCalledWith('http://localhost:8000/api/v1/leads/1/aktivitaeten/');
  });

  it('renderEmail should POST vorlage_id', () => {
    httpSpy.post.mockReturnValue(of({ betreff: 'Test', text: 'Hallo' }));
    service.renderEmail(1, 3).subscribe();
    expect(httpSpy.post).toHaveBeenCalledWith(
      'http://localhost:8000/api/v1/leads/1/render-email/',
      { vorlage_id: 3 }
    );
  });
});

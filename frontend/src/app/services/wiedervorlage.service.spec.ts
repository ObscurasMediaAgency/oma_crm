import { of } from 'rxjs';
import { WiedervorlageService } from './wiedervorlage.service';

describe('WiedervorlageService', () => {
  let service: WiedervorlageService;
  let httpSpy: { get: ReturnType<typeof vi.fn>; post: ReturnType<typeof vi.fn>; patch: ReturnType<typeof vi.fn>; delete: ReturnType<typeof vi.fn> };

  beforeEach(() => {
    httpSpy = { get: vi.fn(), post: vi.fn(), patch: vi.fn(), delete: vi.fn() };
    service = new WiedervorlageService(httpSpy as any);
  });

  it('should be created', () => {
    expect(service).toBeTruthy();
  });

  it('list should GET with params', () => {
    httpSpy.get.mockReturnValue(of({ count: 0, results: [] }));
    service.list({ lead: 1, erledigt: false }).subscribe();
    expect(httpSpy.get).toHaveBeenCalled();
  });

  it('create should POST', () => {
    httpSpy.post.mockReturnValue(of({ id: 1, datum: '2026-05-01' }));
    service.create({ lead: 1, datum: '2026-05-01' }).subscribe();
    expect(httpSpy.post).toHaveBeenCalledWith(
      'http://localhost:8000/api/v1/wiedervorlagen/',
      { lead: 1, datum: '2026-05-01' }
    );
  });

  it('update should PATCH', () => {
    httpSpy.patch.mockReturnValue(of({ id: 1, erledigt: true }));
    service.update(1, { erledigt: true }).subscribe();
    expect(httpSpy.patch).toHaveBeenCalledWith(
      'http://localhost:8000/api/v1/wiedervorlagen/1/',
      { erledigt: true }
    );
  });

  it('delete should DELETE', () => {
    httpSpy.delete.mockReturnValue(of(null));
    service.delete(1).subscribe();
    expect(httpSpy.delete).toHaveBeenCalledWith('http://localhost:8000/api/v1/wiedervorlagen/1/');
  });
});

import { of } from 'rxjs';
import { AufgabeService } from './aufgabe.service';

describe('AufgabeService', () => {
  let service: AufgabeService;
  let httpSpy: { get: ReturnType<typeof vi.fn>; post: ReturnType<typeof vi.fn>; patch: ReturnType<typeof vi.fn>; delete: ReturnType<typeof vi.fn> };

  beforeEach(() => {
    httpSpy = { get: vi.fn(), post: vi.fn(), patch: vi.fn(), delete: vi.fn() };
    service = new AufgabeService(httpSpy as any);
  });

  it('should be created', () => {
    expect(service).toBeTruthy();
  });

  it('list should GET with params', () => {
    httpSpy.get.mockReturnValue(of({ count: 1, results: [] }));
    service.list({ lead: 1 }).subscribe();
    expect(httpSpy.get).toHaveBeenCalled();
    const [url] = httpSpy.get.mock.calls[0];
    expect(url).toBe('http://localhost:8000/api/v1/aufgaben/');
  });

  it('create should POST', () => {
    httpSpy.post.mockReturnValue(of({ id: 1, titel: 'Test' }));
    service.create({ lead: 1, titel: 'Test' }).subscribe();
    expect(httpSpy.post).toHaveBeenCalledWith(
      'http://localhost:8000/api/v1/aufgaben/',
      { lead: 1, titel: 'Test' }
    );
  });

  it('update should PATCH', () => {
    httpSpy.patch.mockReturnValue(of({ id: 1, status: 'ERLEDIGT' }));
    service.update(1, { status: 'ERLEDIGT' }).subscribe();
    expect(httpSpy.patch).toHaveBeenCalledWith(
      'http://localhost:8000/api/v1/aufgaben/1/',
      { status: 'ERLEDIGT' }
    );
  });

  it('delete should DELETE', () => {
    httpSpy.delete.mockReturnValue(of(null));
    service.delete(1).subscribe();
    expect(httpSpy.delete).toHaveBeenCalledWith('http://localhost:8000/api/v1/aufgaben/1/');
  });
});

import { of } from 'rxjs';
import { EmailVorlageService } from './email-vorlage.service';

describe('EmailVorlageService', () => {
  let service: EmailVorlageService;
  let httpSpy: { get: ReturnType<typeof vi.fn>; post: ReturnType<typeof vi.fn>; patch: ReturnType<typeof vi.fn>; delete: ReturnType<typeof vi.fn> };

  beforeEach(() => {
    httpSpy = { get: vi.fn(), post: vi.fn(), patch: vi.fn(), delete: vi.fn() };
    service = new EmailVorlageService(httpSpy as any);
  });

  it('should be created', () => {
    expect(service).toBeTruthy();
  });

  it('list should GET', () => {
    httpSpy.get.mockReturnValue(of({ count: 0, results: [] }));
    service.list().subscribe();
    expect(httpSpy.get).toHaveBeenCalledWith('http://localhost:8000/api/v1/email-vorlagen/');
  });

  it('create should POST', () => {
    httpSpy.post.mockReturnValue(of({ id: 1, name: 'Test' }));
    service.create({ name: 'Test', betreff: 'B', text: 'T' }).subscribe();
    expect(httpSpy.post).toHaveBeenCalledWith(
      'http://localhost:8000/api/v1/email-vorlagen/',
      { name: 'Test', betreff: 'B', text: 'T' }
    );
  });

  it('update should PATCH', () => {
    httpSpy.patch.mockReturnValue(of({ id: 1 }));
    service.update(1, { name: 'Updated' }).subscribe();
    expect(httpSpy.patch).toHaveBeenCalledWith(
      'http://localhost:8000/api/v1/email-vorlagen/1/',
      { name: 'Updated' }
    );
  });

  it('delete should DELETE', () => {
    httpSpy.delete.mockReturnValue(of(null));
    service.delete(1).subscribe();
    expect(httpSpy.delete).toHaveBeenCalledWith('http://localhost:8000/api/v1/email-vorlagen/1/');
  });
});

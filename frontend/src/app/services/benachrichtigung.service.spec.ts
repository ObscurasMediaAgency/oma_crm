import { of } from 'rxjs';
import { BenachrichtigungService } from './benachrichtigung.service';

describe('BenachrichtigungService', () => {
  let service: BenachrichtigungService;
  let httpSpy: { get: ReturnType<typeof vi.fn>; post: ReturnType<typeof vi.fn>; patch: ReturnType<typeof vi.fn>; delete: ReturnType<typeof vi.fn> };

  beforeEach(() => {
    httpSpy = { get: vi.fn(), post: vi.fn(), patch: vi.fn(), delete: vi.fn() };
    service = new BenachrichtigungService(httpSpy as any);
  });

  it('should be created', () => {
    expect(service).toBeTruthy();
  });

  it('getAll should call GET', () => {
    httpSpy.get.mockReturnValue(of({ count: 1, results: [{ id: 1 }] }));
    service.getAll().subscribe(r => expect(r.count).toBe(1));
    expect(httpSpy.get).toHaveBeenCalledWith('http://localhost:8000/api/v1/benachrichtigungen/');
  });

  it('getUnreadCount should call ungelesen endpoint', () => {
    httpSpy.get.mockReturnValue(of({ count: 3 }));
    service.getUnreadCount().subscribe(r => expect(r.count).toBe(3));
    expect(httpSpy.get).toHaveBeenCalledWith('http://localhost:8000/api/v1/benachrichtigungen/ungelesen/');
  });

  it('markAsRead should PATCH gelesen', () => {
    httpSpy.patch.mockReturnValue(of({ id: 1, gelesen: true }));
    service.markAsRead(1).subscribe(r => expect(r.gelesen).toBe(true));
    expect(httpSpy.patch).toHaveBeenCalledWith('http://localhost:8000/api/v1/benachrichtigungen/1/', { gelesen: true });
  });

  it('markAllAsRead should POST alle-gelesen', () => {
    httpSpy.post.mockReturnValue(of({ updated: 5 }));
    service.markAllAsRead().subscribe(r => expect(r.updated).toBe(5));
    expect(httpSpy.post).toHaveBeenCalledWith('http://localhost:8000/api/v1/benachrichtigungen/alle-gelesen/', {});
  });

  it('delete should call DELETE', () => {
    httpSpy.delete.mockReturnValue(of(undefined));
    service.delete(1).subscribe();
    expect(httpSpy.delete).toHaveBeenCalledWith('http://localhost:8000/api/v1/benachrichtigungen/1/');
  });
});

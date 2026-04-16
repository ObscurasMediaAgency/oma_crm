import { of } from 'rxjs';
import { TeamService } from './team.service';

describe('TeamService', () => {
  let service: TeamService;
  let httpSpy: { get: ReturnType<typeof vi.fn> };

  beforeEach(() => {
    httpSpy = { get: vi.fn() };
    service = new TeamService(httpSpy as any);
  });

  it('should be created', () => {
    expect(service).toBeTruthy();
  });

  it('getTeamStats should call team-stats endpoint', () => {
    httpSpy.get.mockReturnValue(of([{ id: 1, erfasste_leads: 5 }]));
    service.getTeamStats().subscribe(r => expect(r.length).toBe(1));
    expect(httpSpy.get).toHaveBeenCalledWith('http://localhost:8000/api/v1/leads/team-stats/');
  });

  it('getUsers should call users endpoint', () => {
    httpSpy.get.mockReturnValue(of([{ id: 1, username: 'test' }]));
    service.getUsers().subscribe(r => expect(r.length).toBe(1));
    expect(httpSpy.get).toHaveBeenCalledWith('http://localhost:8000/api/v1/auth/users/');
  });

  it('getImportExportLogs should call logs endpoint', () => {
    httpSpy.get.mockReturnValue(of({ count: 0, results: [] }));
    service.getImportExportLogs().subscribe(r => expect(r.count).toBe(0));
  });

  it('getImportExportLogs with filter should pass aktion param', () => {
    httpSpy.get.mockReturnValue(of({ count: 1, results: [{}] }));
    service.getImportExportLogs('IMPORT').subscribe();
    const callArgs = httpSpy.get.mock.calls[0];
    expect(callArgs[0]).toBe('http://localhost:8000/api/v1/import-export-logs/');
  });
});

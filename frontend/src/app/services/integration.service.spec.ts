import { of } from 'rxjs';
import { IntegrationService } from './integration.service';

describe('IntegrationService', () => {
  let service: IntegrationService;
  let httpSpy: {
    get: ReturnType<typeof vi.fn>;
    post: ReturnType<typeof vi.fn>;
    patch: ReturnType<typeof vi.fn>;
    delete: ReturnType<typeof vi.fn>;
  };

  const baseUrl = 'http://localhost:8000/api/v1';

  beforeEach(() => {
    httpSpy = { get: vi.fn(), post: vi.fn(), patch: vi.fn(), delete: vi.fn() };
    service = new IntegrationService(httpSpy as any);
  });

  it('should be created', () => {
    expect(service).toBeTruthy();
  });

  // --- Website-Analyse ---

  it('getAnalysen should call GET website-analysen', () => {
    httpSpy.get.mockReturnValue(of({ results: [] }));
    service.getAnalysen().subscribe();
    expect(httpSpy.get).toHaveBeenCalled();
    const [url] = httpSpy.get.mock.calls[0];
    expect(url).toBe(`${baseUrl}/website-analysen/`);
  });

  it('getAnalysen with leadId should pass lead param', () => {
    httpSpy.get.mockReturnValue(of({ results: [] }));
    service.getAnalysen(42).subscribe();
    const [, opts] = httpSpy.get.mock.calls[0];
    expect(opts.params.get('lead')).toBe('42');
  });

  it('scanWebsite should POST to scan endpoint', () => {
    httpSpy.post.mockReturnValue(of({ id: 1, url: 'https://example.com' }));
    service.scanWebsite(5).subscribe(result => {
      expect(result.url).toBe('https://example.com');
    });
    expect(httpSpy.post).toHaveBeenCalledWith(
      `${baseUrl}/website-analysen/scan/`,
      { lead_id: 5 },
    );
  });

  it('scanWebsite with custom url should include it', () => {
    httpSpy.post.mockReturnValue(of({ id: 1 }));
    service.scanWebsite(5, 'https://custom.de').subscribe();
    expect(httpSpy.post).toHaveBeenCalledWith(
      `${baseUrl}/website-analysen/scan/`,
      { lead_id: 5, url: 'https://custom.de' },
    );
  });

  // --- E-Mails ---

  it('getEmails should call GET emails', () => {
    httpSpy.get.mockReturnValue(of({ results: [] }));
    service.getEmails().subscribe();
    const [url] = httpSpy.get.mock.calls[0];
    expect(url).toBe(`${baseUrl}/emails/`);
  });

  it('sendEmail should POST to emails', () => {
    const data = { lead: 1, an: 'a@b.de', betreff: 'Test', text: 'Hi' };
    httpSpy.post.mockReturnValue(of({ id: 1 }));
    service.sendEmail(data).subscribe();
    expect(httpSpy.post).toHaveBeenCalledWith(`${baseUrl}/emails/`, data);
  });

  // --- Webhooks ---

  it('getWebhooks should call GET webhooks', () => {
    httpSpy.get.mockReturnValue(of({ results: [] }));
    service.getWebhooks().subscribe();
    expect(httpSpy.get).toHaveBeenCalledWith(`${baseUrl}/webhooks/`);
  });

  it('createWebhook should POST to webhooks', () => {
    const data = { url: 'https://hook.example.com', event: 'lead.erstellt' as const };
    httpSpy.post.mockReturnValue(of({ id: 1 }));
    service.createWebhook(data).subscribe();
    expect(httpSpy.post).toHaveBeenCalledWith(`${baseUrl}/webhooks/`, data);
  });

  it('updateWebhook should PATCH webhooks/:id', () => {
    httpSpy.patch.mockReturnValue(of({ id: 1 }));
    service.updateWebhook(3, { aktiv: false }).subscribe();
    expect(httpSpy.patch).toHaveBeenCalledWith(`${baseUrl}/webhooks/3/`, { aktiv: false });
  });

  it('deleteWebhook should DELETE webhooks/:id', () => {
    httpSpy.delete.mockReturnValue(of(undefined));
    service.deleteWebhook(3).subscribe();
    expect(httpSpy.delete).toHaveBeenCalledWith(`${baseUrl}/webhooks/3/`);
  });

  it('testWebhook should POST to test endpoint', () => {
    httpSpy.post.mockReturnValue(of({ erfolg: true }));
    service.testWebhook(5).subscribe();
    expect(httpSpy.post).toHaveBeenCalledWith(`${baseUrl}/webhooks/5/test/`, {});
  });

  it('getWebhookLogs should GET logs endpoint', () => {
    httpSpy.get.mockReturnValue(of([]));
    service.getWebhookLogs(5).subscribe();
    expect(httpSpy.get).toHaveBeenCalledWith(`${baseUrl}/webhooks/5/logs/`);
  });

  // --- API-Keys ---

  it('getApiKeys should call GET api-keys', () => {
    httpSpy.get.mockReturnValue(of({ results: [] }));
    service.getApiKeys().subscribe();
    expect(httpSpy.get).toHaveBeenCalledWith(`${baseUrl}/api-keys/`);
  });

  it('createApiKey should POST with name', () => {
    httpSpy.post.mockReturnValue(of({ id: 1, key: 'abc' }));
    service.createApiKey('Test Key').subscribe();
    expect(httpSpy.post).toHaveBeenCalledWith(`${baseUrl}/api-keys/`, { name: 'Test Key' });
  });

  it('deleteApiKey should DELETE api-keys/:id', () => {
    httpSpy.delete.mockReturnValue(of(undefined));
    service.deleteApiKey(2).subscribe();
    expect(httpSpy.delete).toHaveBeenCalledWith(`${baseUrl}/api-keys/2/`);
  });

  it('regenerateApiKey should POST to regenerate endpoint', () => {
    httpSpy.post.mockReturnValue(of({ id: 2, key: 'newkey' }));
    service.regenerateApiKey(2).subscribe();
    expect(httpSpy.post).toHaveBeenCalledWith(`${baseUrl}/api-keys/2/regenerate/`, {});
  });
});

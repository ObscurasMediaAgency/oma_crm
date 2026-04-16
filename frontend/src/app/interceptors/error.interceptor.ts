import { HttpErrorResponse, HttpInterceptorFn } from '@angular/common/http';
import { inject } from '@angular/core';
import { catchError, throwError } from 'rxjs';
import { LoggingService } from '../services/logging.service';

export const errorInterceptor: HttpInterceptorFn = (req, next) => {
  const logger = inject(LoggingService);
  const start = Date.now();

  return next(req).pipe(
    catchError((error: HttpErrorResponse) => {
      const duration = Date.now() - start;
      const url = req.urlWithParams;

      if (error.status === 0) {
        logger.error(`Netzwerkfehler: ${req.method} ${url} (${duration}ms) — Server nicht erreichbar`);
      } else if (error.status === 401) {
        logger.warn(`Auth-Fehler: ${req.method} ${url} — 401 Unauthorized`);
      } else if (error.status === 403) {
        logger.warn(`Zugriff verweigert: ${req.method} ${url} — 403 Forbidden`);
      } else if (error.status >= 500) {
        logger.error(`Server-Fehler: ${req.method} ${url} — ${error.status} (${duration}ms)`, error.error);
      } else {
        logger.warn(`HTTP-Fehler: ${req.method} ${url} — ${error.status} (${duration}ms)`, error.error);
      }

      return throwError(() => error);
    })
  );
};

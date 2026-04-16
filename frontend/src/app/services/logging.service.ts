import { Injectable, isDevMode } from '@angular/core';

export enum LogLevel {
  DEBUG = 0,
  INFO = 1,
  WARN = 2,
  ERROR = 3,
}

@Injectable({ providedIn: 'root' })
export class LoggingService {
  private level = isDevMode() ? LogLevel.DEBUG : LogLevel.WARN;

  debug(message: string, ...args: unknown[]): void {
    if (this.level <= LogLevel.DEBUG) {
      console.debug(`[DEBUG] ${this._ts()} ${message}`, ...args);
    }
  }

  info(message: string, ...args: unknown[]): void {
    if (this.level <= LogLevel.INFO) {
      console.info(`[INFO]  ${this._ts()} ${message}`, ...args);
    }
  }

  warn(message: string, ...args: unknown[]): void {
    if (this.level <= LogLevel.WARN) {
      console.warn(`[WARN]  ${this._ts()} ${message}`, ...args);
    }
  }

  error(message: string, ...args: unknown[]): void {
    console.error(`[ERROR] ${this._ts()} ${message}`, ...args);
  }

  /** Log-Level zur Laufzeit ändern */
  setLevel(level: LogLevel): void {
    this.level = level;
  }

  private _ts(): string {
    return new Date().toISOString().slice(11, 23);
  }
}

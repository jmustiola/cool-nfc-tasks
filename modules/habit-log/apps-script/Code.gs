const LOG_SHEET = 'log';
const SUMMARY_SHEET = 'resumen';
const DEBOUNCE_MS = 60 * 1000;
const ID_RE = /^[a-z0-9][a-z0-9_-]{0,31}$/;

function doGet() {
  return reply({ ok: false, error: 'method_not_allowed' });
}

function doPost(e) {
  try {
    const token = PropertiesService.getScriptProperties().getProperty('API_TOKEN') || '';
    if (token.length < 16) return reply({ ok: false, error: 'not_configured' });

    const raw = (e && e.postData && typeof e.postData.contents === 'string')
      ? e.postData.contents
      : '';
    if (!raw || raw.length > 1024) return reply({ ok: false, error: 'invalid_size' });

    let body;
    try {
      body = JSON.parse(raw);
    } catch (_) {
      return reply({ ok: false, error: 'invalid_json' });
    }

    if (!body || typeof body !== 'object' || Array.isArray(body)) {
      return reply({ ok: false, error: 'invalid_payload' });
    }
    if (typeof body.token !== 'string' || !safeEqual(body.token, token)) {
      return reply({ ok: false, error: 'unauthorized' });
    }

    const habito = normStr(body.habito);
    const evento = body.evento === undefined ? 'log' : normStr(body.evento);
    const origen = (body.origen === undefined || body.origen === '')
      ? 'nfc-macrodroid'
      : normStr(body.origen);

    if (!habito || !ID_RE.test(habito)) return reply({ ok: false, error: 'invalid_habit' });
    if (evento !== 'log' && evento !== 'undo') return reply({ ok: false, error: 'invalid_event' });
    if (!origen || !ID_RE.test(origen)) return reply({ ok: false, error: 'invalid_origin' });

    const lock = LockService.getScriptLock();
    if (!lock.tryLock(10000)) return reply({ ok: false, error: 'busy' });

    try {
      const ss = SpreadsheetApp.getActiveSpreadsheet();
      const tz = ss.getSpreadsheetTimeZone();
      const logSheet = ss.getSheetByName(LOG_SHEET);
      const summarySheet = ss.getSheetByName(SUMMARY_SHEET);
      if (!logSheet || !summarySheet) return reply({ ok: false, error: 'missing_sheets' });

      // Allowlist leída directo de resumen!A2:A
      const lastSummary = summarySheet.getLastRow();
      const allowed = lastSummary >= 2
        ? summarySheet.getRange(2, 1, lastSummary - 1, 1).getValues()
            .map(r => String(r[0] || '').trim().toLowerCase())
            .filter(v => ID_RE.test(v))
        : [];
      if (!allowed.includes(habito)) return reply({ ok: false, error: 'habit_not_allowed' });

      const now = new Date();
      const nowMs = now.getTime();
      const fecha = Utilities.formatDate(now, tz, 'yyyy-MM-dd');
      const hora = Utilities.formatDate(now, tz, 'HH:mm:ss');
      const iso = Utilities.formatDate(now, tz, "yyyy-MM-dd'T'HH:mm:ssXXX");

      // Conteo de hoy y último log activo (para debounce y undo)
      const lastLog = logSheet.getLastRow();
      let hoy = 0;
      let lastActiveLogMs = null;

      if (lastLog >= 2) {
        const rows = logSheet.getRange(2, 1, lastLog - 1, 6).getValues();
        for (const [ts, , , , rowHabito, rowEvento] of rows) {
          if (String(rowHabito || '').trim().toLowerCase() !== habito) continue;
          const ev = String(rowEvento || '').trim().toLowerCase();
          if (ev !== 'log' && ev !== 'undo') continue;

          const ms = Number(ts);
          if (!Number.isFinite(ms)) continue;

          if (Utilities.formatDate(new Date(ms), tz, 'yyyy-MM-dd') === fecha) {
            hoy += ev === 'log' ? 1 : -1;
          }
          lastActiveLogMs = ev === 'log' ? ms : null;
        }
      }

      if (evento === 'log' && lastActiveLogMs !== null) {
        const elapsed = nowMs - lastActiveLogMs;
        if (elapsed >= 0 && elapsed < DEBOUNCE_MS) {
          return reply({ ok: false, error: 'debounced', habito, hoy });
        }
      }
      if (evento === 'undo' && hoy <= 0) {
        return reply({ ok: false, error: 'nothing_to_undo', habito, hoy: 0 });
      }

      logSheet.appendRow([nowMs, iso, fecha, "'" + hora, habito, evento, origen]);
      return reply({
        ok: true,
        habito,
        evento,
        hoy: evento === 'log' ? hoy + 1 : hoy - 1
      });
    } finally {
      lock.releaseLock();
    }
  } catch (err) {
    console.error(err);
    return reply({ ok: false, error: 'internal_error' });
  }
}

function normStr(value) {
  return typeof value === 'string' ? value.trim().toLowerCase() : null;
}

function safeEqual(a, b) {
  if (a.length !== b.length) return false;
  let diff = 0;
  for (let i = 0; i < a.length; i++) diff |= a.charCodeAt(i) ^ b.charCodeAt(i);
  return diff === 0;
}

function reply(data) {
  return ContentService
    .createTextOutput(JSON.stringify(data))
    .setMimeType(ContentService.MimeType.JSON);
}

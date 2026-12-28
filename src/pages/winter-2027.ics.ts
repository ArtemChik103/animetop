import winterEval from '../../public/data/winter_2027_eval_report.json';
import winterV2 from '../../public/data/winter_2027_predictions_v2.json';

function escIcs(s: unknown): string {
  return String(s ?? '')
    .replace(/\\/g, '\\\\')
    .replace(/;/g, '\\;')
    .replace(/,/g, '\\,')
    .replace(/\r?\n/g, ' ');
}

export async function GET() {
  const basePrefix = (import.meta.env.BASE_URL || '/').replace(/\/+$/, '');
  const siteOrigin = (import.meta.env.SITE || 'https://artemchik103.github.io').replace(/\/+$/, '');
  const urlBase = `${siteOrigin}${basePrefix}`;
  const dtStamp = '20261229T000000Z';

  const topList = (winterV2.items || []).slice(0, 5).map((x) => x.en).join(', ');
  const events = [
    {
      uid: 'winter-2027-start@animetop',
      dtStart: '20270104',
      dtEnd: '20270105',
      summary: 'Winter 2027 Anime Season Premiere (Forecast vs Reality Tracking)',
      desc: `Tracked ${winterEval.v2_predicted_titles || 40} titles. Frozen t0 & v2_t0 baselines active. Top v2: ${topList}.`,
      url: `${urlBase}/winter-2027/#winter-2027-tracker`,
    },
    {
      uid: 'winter-2027-week2@animetop',
      dtStart: '20270118',
      dtEnd: '20270119',
      summary: 'AnimeTop Winter 2027 Checkpoint — Week 2',
      desc: 'First paired evaluation of frozen t0 vs Empirical Bayes v2_t0 against live Honest CQI scores (MAE, RMSE, Spearman rho, Kendall tau).',
      url: `${urlBase}/winter-2027/#winter-2027-tracker`,
    },
    {
      uid: 'winter-2027-week6@animetop',
      dtStart: '20270215',
      dtEnd: '20270216',
      summary: 'AnimeTop Winter 2027 Checkpoint — Week 6 (Mid-Season)',
      desc: 'Mid-season calibration check and studio-risk audit for Winter 2027.',
      url: `${urlBase}/winter-2027/#winter-2027-tracker`,
    },
    {
      uid: 'winter-2027-final@animetop',
      dtStart: '20270405',
      dtEnd: '20270406',
      summary: 'AnimeTop Winter 2027 Checkpoint — Season Finale',
      desc: 'Final Forecast vs Reality verdict: frozen t0 vs v2_t0 vs final Honest CQI + Spring 2027 t0 handover.',
      url: `${urlBase}/winter-2027/#spring-2027-t0`,
    },
  ];

  const lines = [
    'BEGIN:VCALENDAR',
    'VERSION:2.0',
    'PRODID:-//AnimeTop//Honest CQI Winter 2027 Checkpoints//EN',
    'CALSCALE:GREGORIAN',
    'METHOD:PUBLISH',
    'X-WR-CALNAME:AnimeTop Winter 2027 Checkpoints',
  ];
  for (const ev of events) {
    lines.push(
      'BEGIN:VEVENT',
      `UID:${ev.uid}`,
      `DTSTAMP:${dtStamp}`,
      `DTSTART;VALUE=DATE:${ev.dtStart}`,
      `DTEND;VALUE=DATE:${ev.dtEnd}`,
      `SUMMARY:${escIcs(ev.summary)}`,
      `DESCRIPTION:${escIcs(ev.desc)}`,
      `URL:${ev.url}`,
      'END:VEVENT'
    );
  }
  lines.push('END:VCALENDAR', '');

  return new Response(lines.join('\r\n'), {
    headers: {
      'Content-Type': 'text/calendar; charset=utf-8',
      'Content-Disposition': 'attachment; filename="animetop-winter-2027.ics"',
    },
  });
}

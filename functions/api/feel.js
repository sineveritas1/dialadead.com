import {rest,options} from '../_rest.js';
// GET /api/feel?date=1977-05-08 or ?q=Cornell 77 — the MCP feel_show answer.
export const onRequestOptions=options;
export const onRequestGet=rest('feel_show',q=>q('date')?{date:q('date')}:q('q')?{query:q('q')}:'Add a date, e.g. /api/feel?date=1977-05-08');

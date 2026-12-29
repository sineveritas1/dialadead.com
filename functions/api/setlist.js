import {rest,options} from '../_rest.js';
// GET /api/setlist?date=1977-05-08 — the MCP get_setlist answer.
export const onRequestOptions=options;
export const onRequestGet=rest('get_setlist',q=>/^\d{4}-\d{2}-\d{2}$/.test(q('date'))?{date:q('date')}:'Add a date, e.g. /api/setlist?date=1977-05-08');

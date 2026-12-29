import {rest,options} from '../_rest.js';
// GET /api/shows?q=Wall of Sound Boston&limit=10 — the MCP find_show answer.
export const onRequestOptions=options;
export const onRequestGet=rest('find_show',q=>q('q')?{query:q('q'),limit:q('limit')||null}:'Add a search, e.g. /api/shows?q=Cornell 77');

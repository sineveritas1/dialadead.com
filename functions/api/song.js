import {rest,options} from '../_rest.js';
// GET /api/song?name=Dark Star&year=1972&limit=10 — the MCP search_song answer.
export const onRequestOptions=options;
export const onRequestGet=rest('search_song',q=>!q('name')?'Add a song, e.g. /api/song?name=Dark Star&year=1972':q('year')&&!/^19\d\d$/.test(q('year'))?'year must look like 1972':{song:q('name'),limit:q('limit')||null,...(q('year')?{year:+q('year')}:{})});

import {rest,options} from '../_rest.js';
// GET /api/data lists the open tables; /api/data?table=closest_nights&limit=5 reads one — the MCP dead_data answer.
export const onRequestOptions=options;
export const onRequestGet=rest('dead_data',q=>({table:q('table')||undefined,find:q('find'),sort:q('sort')||undefined,order:q('order')||undefined,limit:q('limit')||null,offset:q('offset')||null,...(/^19\d\d$/.test(q('year'))?{year:+q('year')}:{})}));

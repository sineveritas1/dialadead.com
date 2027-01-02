import {rest,options} from '../_rest.js';
// GET /api/match?like=1977-05-08 or ?show=long&singer=jerry&comeback=big&q=Brent era — the MCP match_show answer.
export const onRequestOptions=options;
const TRAITS=['like','show','songs','flow','comeback','singer'];
export const onRequestGet=rest('match_show',q=>!TRAITS.some(q)?'Add a night or a trait, e.g. /api/match?like=1977-05-08 or /api/match?show=long&singer=jerry':
  {...Object.fromEntries(TRAITS.filter(q).map(k=>[k,q(k)])),...(q('q')?{query:q('q')}:{}),limit:q('limit')||null});

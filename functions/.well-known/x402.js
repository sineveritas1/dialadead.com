import {json} from '../_lib.js';
import {prices} from '../_x402.js';
// GET /.well-known/x402 — the price list: everything is free, the tip is optional.
export const onRequestGet=({env})=>json(prices(env),200,{'Cache-Control':'public, max-age=300'});

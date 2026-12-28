import {feed,rss} from './_today.js';
export const onRequest=c=>feed(c,'application/rss+xml',rss);

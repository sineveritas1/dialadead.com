import {feed,jsonFeed} from './_today.js';
export const onRequest=c=>feed(c,'application/feed+json',jsonFeed);

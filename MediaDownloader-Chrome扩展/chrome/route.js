function mediaRoute(raw) {
  let u;
  try { u = new URL(raw); } catch { return null; }
  if (u.protocol !== 'https:' || u.username || u.password || u.port) return null;
  if (['x.com','www.x.com','twitter.com','www.twitter.com','mobile.twitter.com'].includes(u.hostname)) {
    const x=u.pathname.match(/^\/(?:[a-z0-9_]+|i\/web)\/status\/(\d+)(?:\/video\/([1-9]\d*))?\/?$/i);
    return x ? {type:'x-post',post:x[1],index:x[2]||null} : null;
  }
  if (['reddit.com','www.reddit.com','old.reddit.com'].includes(u.hostname) &&
      /\/comments\/[a-z0-9]+(?:\/|$)/i.test(u.pathname)) return {type:'post'};
  if (!['packaged-media.redd.it','v.redd.it'].includes(u.hostname) ||
      !/\.mp4$/i.test(u.pathname)) return null;
  const id = u.pathname.split('/')[1];
  // Do not include query parameters in the filename, status or extension storage.
  return {type:'mp4', filename:'Reddit-'+(/^[a-z0-9_-]{1,64}$/i.test(id)?id:'video')+'.mp4'};
}
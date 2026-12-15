(function(){
  const raw=(window.AQUAENHANCE_CONFIG||{}).repoUrl;
  let url=null;
  // On a standard project Pages domain infer only the repository path that hosts this site.
  if(raw){try{const u=new URL(raw);if(u.protocol==='https:'&&u.hostname==='github.com'&&/^\/[^/]+\/[^/]+\/?$/.test(u.pathname))url=u.href;}catch{}}
  if(!url&&location.hostname.endsWith('.github.io')){
    const owner=location.hostname.slice(0,-'.github.io'.length), repo=location.pathname.split('/').filter(Boolean)[0];
    if(owner&&repo)url='https://github.com/'+encodeURIComponent(owner)+'/'+encodeURIComponent(repo);
  }
  if(url){const a=document.getElementById('repo-link');a.href=url;a.hidden=false;document.getElementById('repo-status').textContent='Kaynak kodu, deney notebook’ları ve iş takibi:';}
})();

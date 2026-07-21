// Stage 29 lazy route chunk: core analytical pages.
export const moduleId = 'core';
export const routes = ['dashboard','audit','seo','pagespeed','report','settings'];
export function activate(ctx={}){
  const bag = window.__seoAuditLazyModules = window.__seoAuditLazyModules || {};
  bag.core = {loaded:true, routes, activatedAt:new Date().toISOString(), lastPage:ctx.page||''};
  return bag.core;
}

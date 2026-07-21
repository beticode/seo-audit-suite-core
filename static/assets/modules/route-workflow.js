// Stage 29 lazy route chunk: project, batch and report-pack workflows.
export const moduleId = 'workflow';
export const routes = ['projects','batch','packs'];
export function activate(ctx={}){
  const bag = window.__seoAuditLazyModules = window.__seoAuditLazyModules || {};
  bag.workflow = {loaded:true, routes, activatedAt:new Date().toISOString(), lastPage:ctx.page||''};
  return bag.workflow;
}

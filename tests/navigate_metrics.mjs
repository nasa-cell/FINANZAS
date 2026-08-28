#!/usr/bin/env node

export default async function run(page, ui) {
    await page.waitForLoadState('networkidle');
    
    // Hacer clic en Métricas
    const snapshot = await ui.snapshot();
    const metricsButton = snapshot.match(/@(e\d+)[^\n]*Métricas/)?.[1];
    if (metricsButton) {
        await ui.click(`@${metricsButton}`);
        await page.waitForTimeout(1500);
    }
    
    return { ready: true };
}

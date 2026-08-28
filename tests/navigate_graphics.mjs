#!/usr/bin/env node

export default async function run(page, ui) {
    await page.waitForLoadState('networkidle');
    
    // Hacer clic en Gráficos
    const snapshot = await ui.snapshot();
    const graphicsButton = snapshot.match(/@(e\d+)[^\n]*Gráficos/)?.[1];
    if (graphicsButton) {
        await ui.click(`@${graphicsButton}`);
        await page.waitForTimeout(2000);
    }
    
    return { ready: true };
}

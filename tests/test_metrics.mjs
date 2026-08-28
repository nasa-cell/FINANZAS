#!/usr/bin/env node

/**
 * Script para probar que la sección de métricas carga correctamente
 */

export default async function run(page, ui) {
    // Esperar a que la página esté lista
    await page.waitForLoadState('networkidle');
    
    // Buscar botón de Métricas
    const snapshot = await ui.snapshot();
    const metricsButton = snapshot.match(/@(e\d+)[^\n]*Métricas/)?.[1];
    if (!metricsButton) {
        return { error: 'No se encontró botón de Métricas' };
    }
    
    console.log(`✅ Haciendo clic en Métricas...`);
    
    // Hacer clic en Métricas
    await ui.click(`@${metricsButton}`);
    await page.waitForTimeout(2000);
    
    // Tomar snapshot completo con contenido
    const fullSnapshot = await ui.snapshot({ full: true });
    
    // Verificar que se cargen los datos
    const hasML = fullSnapshot.includes('Modelos ML') || fullSnapshot.includes('ML');
    const hasDL = fullSnapshot.includes('Modelos DL') || fullSnapshot.includes('DL');
    const hasNLP = fullSnapshot.includes('Análisis NLP') || fullSnapshot.includes('NLP');
    
    // Mostrar el contenido para debugging
    console.log('\n📊 Contenido de la página:');
    console.log(fullSnapshot.substring(0, 1500));
    
    return {
        metricsVisible: {
            'Modelos ML': hasML,
            'Modelos DL': hasDL,
            'Análisis NLP': hasNLP
        },
        contentLength: fullSnapshot.length,
        fullContent: fullSnapshot
    };
}

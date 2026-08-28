#!/usr/bin/env node

/**
 * Script para verificar que todos los endpoints API funcionen
 */

const baseURL = 'http://127.0.0.1:5000';

async function testAPI(endpoint) {
    try {
        const response = await fetch(`${baseURL}${endpoint}`);
        const data = await response.json();
        return {
            endpoint,
            status: response.status,
            ok: response.ok,
            data: data
        };
    } catch (error) {
        return {
            endpoint,
            error: error.message
        };
    }
}

async function main() {
    console.log('🧪 Probando APIs del Dashboard...\n');
    
    const endpoints = [
        '/health',
        '/api/métricas',
        '/api/gráficos',
        '/resultados',
        '/informes',
        '/modelos'
    ];
    
    for (const endpoint of endpoints) {
        const result = await testAPI(endpoint);
        if (result.error) {
            console.log(`❌ ${endpoint} - Error: ${result.error}`);
        } else {
            console.log(`✅ ${endpoint} - Status: ${result.status}`);
            if (result.data.status) {
                console.log(`   └─ Status: ${result.data.status}`);
            }
        }
    }
}

main();

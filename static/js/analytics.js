/* AEGIS — Analytics View */

let categoryChartInstance = null;
let failuresChartInstance = null;
let revenueTypeChartInstance = null;

async function loadAnalytics() {
    try {
        const [breakdown, revenue, performance] = await Promise.all([
            api('/api/analytics/validation-breakdown'),
            api('/api/analytics/revenue-by-type'),
            api('/api/analytics/processor-performance'),
        ]);
        renderCategoryBreakdown(breakdown);
        renderTopFailures(breakdown.top_failures);
        renderRevenueByType(revenue);
        renderProcessorPerformance(performance);
    } catch (e) {
        console.error('Analytics load failed:', e);
    }
}

function renderCategoryBreakdown(data) {
    const colors = getThemeColors();
    if (categoryChartInstance) categoryChartInstance.destroy();
    const ctx = document.getElementById('categoryBreakdownChart').getContext('2d');

    const categories = Object.keys(data.category_breakdown);
    const statuses = ['Pass', 'Fail', 'Warning', 'N/A'];
    const colorMap = { Pass: colors.success, Fail: colors.danger, Warning: colors.warning, 'N/A': colors.textMuted };

    const datasets = statuses.filter(s =>
        categories.some(c => (data.category_breakdown[c][s] || 0) > 0)
    ).map(s => ({
        label: s,
        data: categories.map(c => data.category_breakdown[c][s] || 0),
        backgroundColor: colorMap[s],
        borderRadius: 4,
        barThickness: 20,
    }));

    categoryChartInstance = new Chart(ctx, {
        type: 'bar',
        data: { labels: categories, datasets },
        options: {
            responsive: true, maintainAspectRatio: false,
            plugins: { legend: { position: 'top', labels: { color: colors.textSecondary, font: { size: 11 } } } },
            scales: {
                x: { stacked: true, grid: { display: false }, ticks: { color: colors.textMuted, font: { size: 11 } } },
                y: { stacked: true, grid: { color: colors.gridColor }, ticks: { color: colors.textMuted, font: { size: 11 }, stepSize: 5 } },
            },
        },
    });
}

function renderTopFailures(failures) {
    const colors = getThemeColors();
    if (failuresChartInstance) failuresChartInstance.destroy();
    const ctx = document.getElementById('topFailuresChart').getContext('2d');

    if (!failures || failures.length === 0) {
        failuresChartInstance = new Chart(ctx, {
            type: 'bar',
            data: { labels: ['No failures'], datasets: [{ data: [0], backgroundColor: colors.success }] },
            options: { responsive: true, maintainAspectRatio: false, plugins: { legend: { display: false } } },
        });
        return;
    }

    // Create gradient for bars
    const barGradient = ctx.createLinearGradient(0, 0, ctx.canvas.width, 0);
    barGradient.addColorStop(0, colors.danger);
    barGradient.addColorStop(1, 'rgba(239, 68, 68, 0.4)');

    failuresChartInstance = new Chart(ctx, {
        type: 'bar',
        data: {
            labels: failures.map(f => f.check),
            datasets: [{
                label: 'Failures',
                data: failures.map(f => f.count),
                backgroundColor: barGradient,
                borderColor: colors.danger,
                borderWidth: 0,
                borderRadius: 3,
                borderSkipped: false,
                barPercentage: 0.5,
                categoryPercentage: 0.9,
            }],
        },
        options: {
            indexAxis: 'y', responsive: true, maintainAspectRatio: false,
            plugins: {
                legend: { display: false },
                tooltip: {
                    backgroundColor: 'rgba(0,0,0,0.8)',
                    titleFont: { size: 12 },
                    bodyFont: { size: 11 },
                    callbacks: {
                        label: function(ctx) { return ctx.parsed.x + ' failure(s)'; }
                    }
                }
            },
            scales: {
                x: {
                    grid: { color: colors.gridColor, drawBorder: false },
                    ticks: { color: colors.textMuted, font: { size: 11 }, stepSize: 1 },
                    beginAtZero: true,
                },
                y: {
                    grid: { display: false },
                    ticks: { color: colors.textSecondary, font: { size: 10, weight: 500 }, padding: 8 },
                },
            },
            layout: { padding: { left: 4, right: 12 } },
        },
    });
}

function renderRevenueByType(data) {
    const colors = getThemeColors();
    if (revenueTypeChartInstance) revenueTypeChartInstance.destroy();
    const ctx = document.getElementById('revenueTypeChart').getContext('2d');

    const typeColors = { Materials: colors.accent, Spares: colors.warning, Services: colors.info };

    revenueTypeChartInstance = new Chart(ctx, {
        type: 'doughnut',
        data: {
            labels: data.map(d => `${d.type} (${d.count})`),
            datasets: [{
                data: data.map(d => d.revenue),
                backgroundColor: data.map(d => typeColors[d.type] || colors.textMuted),
                borderWidth: 0, hoverOffset: 8,
            }],
        },
        options: {
            responsive: true, maintainAspectRatio: false,
            cutout: '60%',
            plugins: {
                legend: { position: 'bottom', labels: { color: colors.textSecondary, font: { size: 11 }, padding: 10 } },
                tooltip: {
                    callbacks: {
                        label: function (ctx) {
                            return ctx.label + ': $' + ctx.parsed.toLocaleString();
                        }
                    }
                }
            },
        },
    });
}

function renderProcessorPerformance(data) {
    const tbody = document.getElementById('processorTableBody');
    tbody.innerHTML = data.map(p => {
        const rating = p.avg_score >= 90 ? '⭐⭐⭐⭐⭐' : p.avg_score >= 70 ? '⭐⭐⭐⭐' : p.avg_score >= 50 ? '⭐⭐⭐' : '⭐⭐';
        const scoreColor = p.avg_score >= 90 ? 'var(--success)' : p.avg_score >= 60 ? 'var(--warning)' : 'var(--danger)';
        return `
            <tr>
                <td><strong>${p.processor}</strong><br><span style="font-size:11px;color:var(--text-muted);">${p.username}</span></td>
                <td>${p.order_count}</td>
                <td style="color:${scoreColor};font-weight:600;">${p.avg_score}%</td>
                <td>${rating}</td>
            </tr>`;
    }).join('');
}

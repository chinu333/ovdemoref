/* AEGIS — Dashboard Charts & Data */

let statusChartInstance = null;
let typeChartInstance = null;
let regionChartInstance = null;

async function loadDashboard() {
    try {
        const data = await api('/api/dashboard/summary');
        renderKPIs(data);
        renderRecentOrders(data.recent_orders);
        renderDashboardCharts(data);
    } catch (e) {
        console.error('Dashboard load failed:', e);
    }
}

function renderKPIs(data) {
    document.getElementById('kpiTotalOrders').textContent = data.total_orders;
    document.getElementById('kpiPassRate').textContent = data.pass_rate + '%';
    document.getElementById('kpiPending').textContent = data.total_pending;

    const rev = data.total_revenue;
    if (rev >= 1e6) document.getElementById('kpiRevenue').textContent = '$' + (rev / 1e6).toFixed(1) + 'M';
    else if (rev >= 1e3) document.getElementById('kpiRevenue').textContent = '$' + (rev / 1e3).toFixed(1) + 'K';
    else document.getElementById('kpiRevenue').textContent = '$' + rev.toFixed(0);
}

function renderRecentOrders(orders) {
    const tbody = document.getElementById('recentOrdersBody');
    tbody.innerHTML = orders.map(o => `
        <tr onclick="switchView('orders'); setTimeout(() => viewOrder(${o.id}), 300);">
            <td><strong>${o.sales_order_number}</strong></td>
            <td>${o.customer_name}</td>
            <td>${o.order_type}</td>
            <td>${formatCurrency(o.total_amount, o.currency)}</td>
            <td>${renderScore(o.validation_score)}</td>
            <td>${renderBadge(o.status)}</td>
            <td>${o.created_at ? new Date(o.created_at).toLocaleDateString() : '—'}</td>
        </tr>
    `).join('');
}

function renderDashboardCharts(data) {
    const colors = getThemeColors();

    // Status Doughnut
    if (statusChartInstance) statusChartInstance.destroy();
    const statusCtx = document.getElementById('statusChart').getContext('2d');
    const statusLabels = Object.keys(data.by_status);
    const statusValues = Object.values(data.by_status);
    const statusColors = statusLabels.map(s => {
        const m = { Booked: colors.success, Validated: colors.accent, 'Pending Validation': colors.info, Draft: colors.textMuted, Failed: colors.danger, Rejected: '#dc2626' };
        return m[s] || colors.textMuted;
    });
    statusChartInstance = new Chart(statusCtx, {
        type: 'doughnut',
        data: { labels: statusLabels, datasets: [{ data: statusValues, backgroundColor: statusColors, borderWidth: 0, hoverOffset: 8 }] },
        options: {
            responsive: true, maintainAspectRatio: false,
            plugins: { legend: { position: 'bottom', labels: { color: colors.textSecondary, font: { size: 11 }, padding: 12 } } },
            cutout: '65%',
        },
    });

    // Type Bar
    if (typeChartInstance) typeChartInstance.destroy();
    const typeCtx = document.getElementById('typeChart').getContext('2d');
    const typeLabels = Object.keys(data.by_type);
    const typeValues = Object.values(data.by_type);
    const typeColors = [colors.accent, colors.warning, colors.info];
    typeChartInstance = new Chart(typeCtx, {
        type: 'bar',
        data: { labels: typeLabels, datasets: [{ label: 'Orders', data: typeValues, backgroundColor: typeColors.slice(0, typeLabels.length), borderRadius: 8, barThickness: 40 }] },
        options: {
            responsive: true, maintainAspectRatio: false,
            plugins: { legend: { display: false } },
            scales: {
                x: { grid: { display: false }, ticks: { color: colors.textMuted, font: { size: 11 } } },
                y: { grid: { color: colors.gridColor }, ticks: { color: colors.textMuted, font: { size: 11 }, stepSize: 1 } },
            },
        },
    });

    // Region Pie
    if (regionChartInstance) regionChartInstance.destroy();
    const regionCtx = document.getElementById('regionChart').getContext('2d');
    const regionLabels = Object.keys(data.by_region);
    const regionValues = Object.values(data.by_region);
    const regionColors = ['#06b6d4', '#a855f7', '#f59e0b', '#10b981'];
    regionChartInstance = new Chart(regionCtx, {
        type: 'pie',
        data: { labels: regionLabels, datasets: [{ data: regionValues, backgroundColor: regionColors.slice(0, regionLabels.length), borderWidth: 0 }] },
        options: {
            responsive: true, maintainAspectRatio: false,
            plugins: { legend: { position: 'bottom', labels: { color: colors.textSecondary, font: { size: 11 }, padding: 12 } } },
        },
    });
}

function rebuildCharts() {
    if (document.getElementById('dashboardView').classList.contains('active')) loadDashboard();
    if (document.getElementById('analyticsView').classList.contains('active')) loadAnalytics();
}

/* AEGIS — Main Application Logic */

let authToken = null;
let currentUser = null;
let allOrders = [];

// ══════════════════════════════════
//  API HELPER
// ══════════════════════════════════
async function api(url, options = {}) {
    const headers = { 'Content-Type': 'application/json', ...(options.headers || {}) };
    if (authToken) headers['Authorization'] = `Bearer ${authToken}`;
    const res = await fetch(url, { ...options, headers });
    if (res.status === 401) { logout(); throw new Error('Unauthorized'); }
    if (!res.ok) {
        const err = await res.json().catch(() => ({ detail: 'Request failed' }));
        throw new Error(err.detail || 'Request failed');
    }
    return res.json();
}

async function apiUpload(url, formData) {
    const headers = {};
    if (authToken) headers['Authorization'] = `Bearer ${authToken}`;
    const res = await fetch(url, { method: 'POST', headers, body: formData });
    if (!res.ok) {
        const err = await res.json().catch(() => ({ detail: 'Upload failed' }));
        throw new Error(err.detail || 'Upload failed');
    }
    return res.json();
}

// ══════════════════════════════════
//  AUTH
// ══════════════════════════════════
document.addEventListener('DOMContentLoaded', () => {
    const saved = localStorage.getItem('aegis-token');
    const savedUser = localStorage.getItem('aegis-user');
    if (saved && savedUser) {
        authToken = saved;
        currentUser = JSON.parse(savedUser);
        onLoginSuccess();
    }

    document.getElementById('loginForm').addEventListener('submit', async (e) => {
        e.preventDefault();
        const username = document.getElementById('loginUsername').value.trim();
        const password = document.getElementById('loginPassword').value;
        const errEl = document.getElementById('loginError');
        errEl.textContent = '';
        try {
            const data = await api('/api/auth/login', {
                method: 'POST',
                body: JSON.stringify({ username, password }),
            });
            authToken = data.token;
            currentUser = data.user;
            localStorage.setItem('aegis-token', authToken);
            localStorage.setItem('aegis-user', JSON.stringify(currentUser));
            onLoginSuccess();
        } catch (err) {
            errEl.textContent = err.message || 'Login failed';
        }
    });

    // Navigation
    document.querySelectorAll('.nav-link').forEach(link => {
        link.addEventListener('click', (e) => {
            e.preventDefault();
            const view = link.dataset.view;
            switchView(view);
        });
    });

    document.getElementById('logoutBtn').addEventListener('click', logout);

    // New order
    document.getElementById('newOrderBtn').addEventListener('click', () => {
        if (!hasPermission('orders:create')) { alert('Permission denied'); return; }
        document.getElementById('newOrderModal').style.display = 'flex';
    });
    document.getElementById('addLineBtn').addEventListener('click', addNewLine);
    document.getElementById('newOrderForm').addEventListener('submit', createOrder);

    // Validate tab switching
    document.querySelectorAll('.tab-btn').forEach(btn => {
        btn.addEventListener('click', () => {
            const tab = btn.dataset.tab;
            btn.closest('.panel-tabs').querySelectorAll('.tab-btn').forEach(b => b.classList.remove('active'));
            btn.classList.add('active');
            btn.closest('.glass-card').querySelectorAll('.tab-content').forEach(c => c.classList.remove('active'));
            document.getElementById(tab + 'Tab').classList.add('active');
        });
    });

    // Validate order select
    document.getElementById('validateOrderSelect').addEventListener('change', onValidateOrderSelect);
    document.getElementById('runValidationBtn').addEventListener('click', runValidation);

    // File upload — both modes
    setupNewPoUpload();
    setupFileUpload();

    // Chat
    document.getElementById('chatSendBtn').addEventListener('click', sendChat);
    document.getElementById('chatInput').addEventListener('keypress', (e) => {
        if (e.key === 'Enter') sendChat();
    });

    // Voice button
    document.getElementById('voiceBtn').addEventListener('click', toggleVoice);

    // Filters
    document.getElementById('orderSearch').addEventListener('input', filterOrders);
    document.getElementById('statusFilter').addEventListener('change', filterOrders);
    document.getElementById('typeFilter').addEventListener('change', filterOrders);
});

function onLoginSuccess() {
    document.getElementById('loginModal').style.display = 'none';
    document.getElementById('userName').textContent = currentUser.full_name;
    document.getElementById('userAvatar').textContent = currentUser.full_name.split(' ').map(n => n[0]).join('');
    document.getElementById('logoutBtn').style.display = 'flex';

    // Role-based nav
    const role = currentUser.role;
    document.querySelectorAll('.nav-link').forEach(l => l.style.display = '');
    if (role === 'leadership') {
        document.querySelector('[data-view="validate"]').style.display = 'none';
    }

    // Default view based on role
    if (role === 'leadership') switchView('dashboard');
    else if (role === 'om_processor' || role === 'contracts_admin') switchView('orders');
    else switchView('dashboard');
}

function logout() {
    authToken = null;
    currentUser = null;
    localStorage.removeItem('aegis-token');
    localStorage.removeItem('aegis-user');
    document.getElementById('loginModal').style.display = 'flex';
    document.getElementById('logoutBtn').style.display = 'none';
}

function hasPermission(perm) {
    if (!currentUser) return false;
    const perms = {
        admin: ['*'],
        leadership: ['dashboard:read', 'analytics:read', 'orders:read'],
        reviewer: ['dashboard:read', 'orders:read', 'orders:review', 'validations:approve'],
        contracts_admin: ['dashboard:read', 'orders:read', 'orders:create', 'validations:run', 'documents:upload'],
        om_processor: ['dashboard:read', 'orders:read', 'orders:create', 'validations:run', 'documents:upload'],
    };
    const userPerms = perms[currentUser.role] || [];
    return userPerms.includes('*') || userPerms.includes(perm);
}

// ══════════════════════════════════
//  NAVIGATION
// ══════════════════════════════════
function switchView(viewName) {
    document.querySelectorAll('.view').forEach(v => v.classList.remove('active'));
    document.querySelectorAll('.nav-link').forEach(l => l.classList.remove('active'));
    document.getElementById(viewName + 'View').classList.add('active');
    const navLink = document.querySelector(`[data-view="${viewName}"]`);
    if (navLink) navLink.classList.add('active');

    if (viewName === 'dashboard') loadDashboard();
    else if (viewName === 'orders') loadOrders();
    else if (viewName === 'validate') loadValidateView();
    else if (viewName === 'analytics') loadAnalytics();
}

// ══════════════════════════════════
//  ORDERS
// ══════════════════════════════════
async function loadOrders() {
    try {
        allOrders = await api('/api/orders');
        renderOrdersTable(allOrders);
    } catch (e) { console.error('Load orders failed:', e); }
}

function renderOrdersTable(orders) {
    const tbody = document.getElementById('ordersTableBody');
    tbody.innerHTML = orders.map(o => `
        <tr onclick="viewOrder(${o.id})">
            <td><strong>${o.sales_order_number}</strong></td>
            <td>${o.customer_name}</td>
            <td>${o.order_type}</td>
            <td>${o.po_number || '—'}</td>
            <td>${formatCurrency(o.total_amount, o.currency)}</td>
            <td>${renderScore(o.validation_score)}</td>
            <td>${renderBadge(o.status)}</td>
            <td>
                <button class="btn btn-sm btn-ghost" onclick="event.stopPropagation(); viewOrder(${o.id})" title="View">
                    <i class="fas fa-eye"></i>
                </button>
            </td>
        </tr>
    `).join('');
}

function filterOrders() {
    const search = document.getElementById('orderSearch').value.toLowerCase();
    const statusF = document.getElementById('statusFilter').value;
    const typeF = document.getElementById('typeFilter').value;
    const filtered = allOrders.filter(o => {
        const matchSearch = !search || o.sales_order_number.toLowerCase().includes(search) ||
            o.customer_name.toLowerCase().includes(search) || (o.po_number || '').toLowerCase().includes(search);
        const matchStatus = !statusF || o.status === statusF;
        const matchType = !typeF || o.order_type === typeF;
        return matchSearch && matchStatus && matchType;
    });
    renderOrdersTable(filtered);
}

async function viewOrder(id) {
    try {
        const o = await api(`/api/orders/${id}`);
        document.getElementById('modalOrderTitle').textContent = `${o.sales_order_number} — ${o.customer_name}`;
        document.getElementById('modalOrderBody').innerHTML = renderOrderDetail(o);
        document.getElementById('orderModal').style.display = 'flex';
    } catch (e) { alert('Failed to load order: ' + e.message); }
}

function closeOrderModal() {
    document.getElementById('orderModal').style.display = 'none';
}

function renderOrderDetail(o) {
    let html = `
        <div class="detail-section">
            <div style="display:flex; align-items:center; justify-content:space-between; margin-bottom:12px;">
                <div>${renderBadge(o.status)} ${renderScore(o.validation_score)}</div>
                <div style="display:flex;gap:6px;">
                    ${o.status === 'Validated' && hasPermission('validations:approve') ? `<button class="btn btn-success btn-sm" onclick="bookOrder(${o.id})"><i class="fas fa-check"></i> Book Order</button>` : ''}
                </div>
            </div>
        </div>
        <div class="detail-section">
            <h4>Order Information</h4>
            <div class="detail-grid">
                ${detailField('SO Number', o.sales_order_number)}${detailField('Type', o.order_type)}
                ${detailField('PO Number', o.po_number)}${detailField('Legal Entity', o.legal_entity)}
                ${detailField('Currency', o.currency)}${detailField('Price List', o.price_list)}
                ${detailField('Payment Terms', o.payment_terms)}${detailField('Incoterms', o.incoterms)}
                ${detailField('Warehouse', o.warehouse)}${detailField('Shipping Method', o.shipping_method)}
                ${detailField('Freight Terms', o.freight_terms)}${detailField('Salesperson', o.salesperson)}
                ${detailField('Region', o.region)}${detailField('Created By', o.created_by)}
            </div>
        </div>
        <div class="detail-section">
            <h4>Addresses</h4>
            <div class="detail-grid">
                ${detailField('Shipping', o.shipping_address)}${detailField('Billing', o.billing_address)}
                ${detailField('End User', o.end_user_address || 'N/A')}
            </div>
        </div>
        <div class="detail-section">
            <h4>Line Items (${o.lines.length})</h4>
            <div class="table-wrapper">
                <table class="data-table">
                    <thead><tr><th>#</th><th>SKU</th><th>Description</th><th>Qty</th><th>Price</th><th>Disc%</th><th>Total</th><th>Type</th></tr></thead>
                    <tbody>${o.lines.map(l => `
                        <tr>
                            <td>${l.line_number}</td><td>${l.sku}</td><td>${l.description || ''}</td>
                            <td>${l.quantity}</td><td>${formatCurrency(l.unit_price, o.currency)}</td>
                            <td>${l.discount_percent || 0}%</td><td>${formatCurrency(l.line_total, o.currency)}</td>
                            <td>${l.line_type || 'Standard'}</td>
                        </tr>`).join('')}
                    </tbody>
                </table>
            </div>
        </div>
        <div class="detail-section">
            <h4>Totals</h4>
            <div class="detail-grid">
                ${detailField('Subtotal', formatCurrency(o.subtotal, o.currency))}
                ${detailField('Tax', formatCurrency(o.tax_amount, o.currency))}
                ${detailField('Total', formatCurrency(o.total_amount, o.currency))}
            </div>
        </div>`;

    if (o.validations && o.validations.length > 0) {
        html += `<div class="detail-section"><h4>Validation Checks</h4>`;
        html += renderValidationChecks(o.validations);
        html += `</div>`;
    }

    if (o.documents && o.documents.length > 0) {
        html += `<div class="detail-section"><h4>Documents</h4>`;
        o.documents.forEach(d => {
            html += `<div class="uploaded-file"><i class="fas fa-file"></i><span class="file-name">${d.filename}</span><span class="badge badge-draft">${d.file_type}</span></div>`;
        });
        html += `</div>`;
    }

    if (o.audit_logs && o.audit_logs.length > 0) {
        html += `<div class="detail-section"><h4>Audit Trail</h4>`;
        o.audit_logs.forEach(a => {
            const dt = a.performed_at ? new Date(a.performed_at).toLocaleString() : '';
            html += `<div style="display:flex;gap:10px;margin-bottom:6px;font-size:12px;"><span style="color:var(--text-muted);min-width:140px;">${dt}</span><strong>${a.action}</strong><span style="color:var(--text-secondary);">${a.details || ''}</span></div>`;
        });
        html += `</div>`;
    }

    return html;
}

async function bookOrder(id) {
    if (!confirm('Book this order? This action cannot be undone.')) return;
    try {
        await api(`/api/orders/${id}/book`, { method: 'POST' });
        alert('Order booked successfully!');
        closeOrderModal();
        loadOrders();
    } catch (e) { alert('Booking failed: ' + e.message); }
}

// ══════════════════════════════════
//  VALIDATE VIEW
// ══════════════════════════════════
async function loadValidateView() {
    try {
        const orders = await api('/api/orders');
        const select = document.getElementById('validateOrderSelect');
        select.innerHTML = '<option value="">Select an order to validate...</option>';
        orders.forEach(o => {
            select.innerHTML += `<option value="${o.id}">${o.sales_order_number} — ${o.customer_name} (${o.status})</option>`;
        });
    } catch (e) { console.error(e); }
}

async function onValidateOrderSelect() {
    const orderId = document.getElementById('validateOrderSelect').value;
    const btn = document.getElementById('runValidationBtn');
    if (!orderId) {
        document.getElementById('orderDetailContent').innerHTML = '<p class="placeholder-text">Select an order to view details.</p>';
        btn.disabled = true;
        return;
    }
    try {
        const o = await api(`/api/orders/${orderId}`);
        document.getElementById('orderDetailContent').innerHTML = renderOrderDetail(o);
        btn.disabled = !hasPermission('validations:run');

        if (o.validations && o.validations.length > 0) {
            renderValidationResultsPanel(o.validations, o.validation_score, o.status);
        }
    } catch (e) { console.error(e); }
}

async function runValidation() {
    const orderId = document.getElementById('validateOrderSelect').value;
    if (!orderId) return;
    const btn = document.getElementById('runValidationBtn');
    btn.disabled = true;
    btn.innerHTML = '<span class="spinner"></span> Validating...';
    try {
        const result = await api(`/api/orders/${orderId}/validate`, { method: 'POST' });
        renderValidationResultsPanel(result.checks, result.score, result.status, result.summary);
        onValidateOrderSelect(); // refresh detail
    } catch (e) {
        alert('Validation failed: ' + e.message);
    } finally {
        btn.disabled = false;
        btn.innerHTML = '<i class="fas fa-play"></i> Run Validation';
    }
}

function renderValidationResultsPanel(checks, score, orderStatus, summary) {
    const panel = document.getElementById('validationResults');
    const isPassed = orderStatus === 'Validated' || orderStatus === 'Booked';

    let html = `
        <div class="validation-summary ${isPassed ? 'pass' : 'fail'}">
            <div style="display:flex;align-items:center;justify-content:space-between;">
                <div>
                    <h4>${isPassed ? 'Validation Passed' : 'Validation Issues Found'}</h4>
                    <p>${summary || (isPassed ? 'All CBC checks passed. Order ready for booking.' : 'Review failed checks before proceeding.')}</p>
                </div>
                <div class="score ${isPassed ? 'pass' : 'fail'}">${score || 0}%</div>
            </div>
        </div>`;

    html += renderValidationChecks(checks);
    panel.innerHTML = html;
}

function renderValidationChecks(checks) {
    const categories = {};
    checks.forEach(c => {
        const cat = c.check_category || c.category;
        if (!categories[cat]) categories[cat] = [];
        categories[cat].push(c);
    });

    let html = '';
    for (const [cat, items] of Object.entries(categories)) {
        html += `<div class="validation-category"><div class="validation-category-title">${cat}</div>`;
        items.forEach(c => {
            const status = c.status.toLowerCase();
            const icon = status === 'pass' ? 'fa-circle-check' : status === 'fail' ? 'fa-circle-xmark' : status === 'warning' ? 'fa-triangle-exclamation' : 'fa-circle-minus';
            html += `
                <div class="validation-check">
                    <i class="fas ${icon} check-icon ${status}"></i>
                    <div class="check-info">
                        <div class="check-name">${c.check_name || c.name}</div>
                        <div class="check-explanation">${c.explanation || ''}</div>
                    </div>
                    ${renderBadge(c.status)}
                </div>`;
        });
        html += `</div>`;
    }
    return html;
}

// ══════════════════════════════════
//  FILE UPLOAD
// ══════════════════════════════════
// ══════════════════════════════════
//  VALIDATE MODE SWITCHING
// ══════════════════════════════════
let currentValidateMode = 'new';

function setValidateMode(mode) {
    currentValidateMode = mode;
    document.getElementById('newPoMode').style.display = mode === 'new' ? 'block' : 'none';
    document.getElementById('existingOrderMode').style.display = mode === 'existing' ? 'block' : 'none';
    document.getElementById('modeNewPO').className = mode === 'new' ? 'mode-btn active' : 'mode-btn';
    document.getElementById('modeExisting').className = mode === 'existing' ? 'mode-btn active' : 'mode-btn';

    if (mode === 'existing') loadValidateView();
}

// ══════════════════════════════════
//  NEW PO UPLOAD FLOW
// ══════════════════════════════════
let extractedPoData = null;

function setupNewPoUpload() {
    const area = document.getElementById('newPoUploadArea');
    const input = document.getElementById('newPoFileInput');
    const browseBtn = document.getElementById('newPoBrowseBtn');

    if (!area || !input || !browseBtn) return;

    browseBtn.addEventListener('click', (e) => {
        e.stopPropagation();
        input.value = '';
        input.click();
    });

    area.addEventListener('dragover', (e) => { e.preventDefault(); area.classList.add('dragover'); });
    area.addEventListener('dragleave', () => area.classList.remove('dragover'));
    area.addEventListener('drop', (e) => {
        e.preventDefault();
        area.classList.remove('dragover');
        if (e.dataTransfer.files.length > 0) uploadNewPo(e.dataTransfer.files[0]);
    });

    area.addEventListener('click', (e) => {
        if (e.target === browseBtn || browseBtn.contains(e.target)) return;
        input.value = '';
        input.click();
    });

    input.addEventListener('change', () => {
        if (input.files.length > 0) uploadNewPo(input.files[0]);
    });

    document.getElementById('createAndValidateBtn').addEventListener('click', () => createAndValidate('both'));
    document.getElementById('validateOnlyBtn').addEventListener('click', () => createAndValidate('validate'));
    document.getElementById('createOrderOnlyBtn').addEventListener('click', () => createAndValidate('create'));
}

async function uploadNewPo(file) {
    const statusEl = document.getElementById('newPoStatus');
    statusEl.innerHTML = '<div style="display:flex;align-items:center;gap:8px;color:var(--accent);"><span class="spinner"></span> Uploading & extracting data from <strong>' + escapeHtml(file.name) + '</strong>...</div>';

    const fd = new FormData();
    fd.append('file', file);

    try {
        const data = await apiUpload('/api/po/extract', fd);
        extractedPoData = data;
        statusEl.innerHTML = '<div style="display:flex;align-items:center;gap:8px;color:var(--success);"><i class="fas fa-circle-check"></i> Extracted data from <strong>' + escapeHtml(file.name) + '</strong> — review below and click "Create Order & Validate"</div>';
        populateExtractedFields(data);
        document.getElementById('newPoExtracted').style.display = 'block';
    } catch (e) {
        statusEl.innerHTML = '<div style="display:flex;align-items:center;gap:8px;color:var(--danger);"><i class="fas fa-circle-xmark"></i> Extraction failed: ' + escapeHtml(e.message) + '</div>';
    }
}

function populateExtractedFields(data) {
    document.getElementById('extCustomerName').value = data.customer_name || '';
    document.getElementById('extPoNumber').value = data.po_number || '';
    document.getElementById('extOrderType').value = data.order_type || 'Materials';
    document.getElementById('extCurrency').value = data.currency || 'USD';
    document.getElementById('extPaymentTerms').value = data.payment_terms || 'Net 30';
    document.getElementById('extTotalAmount').value = data.total_amount || 0;
    document.getElementById('extShippingAddr').value = data.shipping_address || '';
    document.getElementById('extBillingAddr').value = data.billing_address || '';

    const tbody = document.getElementById('extLinesBody');
    const lines = data.lines || [];
    if (lines.length === 0) {
        tbody.innerHTML = '<tr><td colspan="6" style="text-align:center;color:var(--text-muted);">No line items extracted — they will be auto-generated during validation</td></tr>';
    } else {
        tbody.innerHTML = lines.map((l, i) => `
            <tr>
                <td>${i + 1}</td>
                <td><input type="text" value="${escapeHtml(l.sku || '')}" class="ext-line-sku" style="width:100px;padding:4px 6px;font-size:12px;"></td>
                <td><input type="text" value="${escapeHtml(l.description || '')}" class="ext-line-desc" style="width:100%;padding:4px 6px;font-size:12px;"></td>
                <td><input type="number" value="${l.quantity || 1}" class="ext-line-qty" style="width:60px;padding:4px 6px;font-size:12px;"></td>
                <td><input type="number" value="${l.unit_price || 0}" class="ext-line-price" step="0.01" style="width:90px;padding:4px 6px;font-size:12px;"></td>
                <td>${formatCurrency(l.line_total || 0, data.currency || 'USD')}</td>
            </tr>
        `).join('');
    }
}

async function createAndValidate(action) {
    // action: 'validate' = validate only, 'create' = create order only, 'both' = create & validate
    const allBtns = ['createAndValidateBtn', 'validateOnlyBtn', 'createOrderOnlyBtn'];
    allBtns.forEach(id => { const b = document.getElementById(id); if (b) b.disabled = true; });

    const activeBtn = action === 'validate' ? 'validateOnlyBtn' : action === 'create' ? 'createOrderOnlyBtn' : 'createAndValidateBtn';
    const btn = document.getElementById(activeBtn);
    const originalHtml = btn.innerHTML;
    btn.innerHTML = '<span class="spinner"></span> Processing...';

    // Gather edited fields
    const lines = [];
    document.querySelectorAll('#extLinesBody tr').forEach((row, i) => {
        const sku = row.querySelector('.ext-line-sku');
        if (!sku) return;
        lines.push({
            sku: sku.value,
            description: row.querySelector('.ext-line-desc')?.value || '',
            quantity: parseFloat(row.querySelector('.ext-line-qty')?.value) || 1,
            unit_price: parseFloat(row.querySelector('.ext-line-price')?.value) || 0,
            line_total: (parseFloat(row.querySelector('.ext-line-qty')?.value) || 1) * (parseFloat(row.querySelector('.ext-line-price')?.value) || 0),
        });
    });

    const payload = {
        customer_name: document.getElementById('extCustomerName').value,
        po_number: document.getElementById('extPoNumber').value,
        order_type: document.getElementById('extOrderType').value,
        currency: document.getElementById('extCurrency').value,
        payment_terms: document.getElementById('extPaymentTerms').value,
        total_amount: parseFloat(document.getElementById('extTotalAmount').value) || 0,
        shipping_address: document.getElementById('extShippingAddr').value,
        billing_address: document.getElementById('extBillingAddr').value,
        lines,
        _temp_file: extractedPoData?._temp_file || '',
        _original_filename: extractedPoData?._original_filename || '',
        action,  // tell backend what to do
    };

    try {
        const result = await api('/api/po/create-and-validate', {
            method: 'POST', body: JSON.stringify(payload),
        });

        if (action === 'validate') {
            // Validate only — show results, no order created
            renderValidationResultsPanel(result.checks, result.score, result.status, result.summary);
            document.getElementById('newPoStatus').innerHTML =
                '<div style="display:flex;align-items:center;gap:8px;color:var(--accent);">' +
                '<i class="fas fa-magnifying-glass-chart"></i> Validation complete — Score: <strong>' + result.score + '%</strong> — ' + result.status + '</div>';
        } else if (action === 'create') {
            // Create only — no validation run
            document.getElementById('newPoStatus').innerHTML =
                '<div style="display:flex;align-items:center;gap:8px;color:var(--success);">' +
                '<i class="fas fa-file-circle-plus"></i> Order <strong>' + result.sales_order_number + '</strong> created successfully. You can validate it later.</div>';
        } else {
            // Both
            renderValidationResultsPanel(result.checks, result.score, result.status, result.summary);
            document.getElementById('newPoStatus').innerHTML =
                '<div style="display:flex;align-items:center;gap:8px;color:var(--success);">' +
                '<i class="fas fa-circle-check"></i> Order <strong>' + result.sales_order_number + '</strong> created &amp; validated — Score: <strong>' + result.score + '%</strong> — ' + result.status + '</div>';
        }
    } catch (e) {
        document.getElementById('newPoStatus').innerHTML =
            '<div style="color:var(--danger);"><i class="fas fa-circle-xmark"></i> ' + escapeHtml(e.message) + '</div>';
    } finally {
        allBtns.forEach(id => { const b = document.getElementById(id); if (b) b.disabled = false; });
        btn.innerHTML = originalHtml;
    }
}

// ══════════════════════════════════
//  EXISTING ORDER — FILE UPLOAD
// ══════════════════════════════════
function setupFileUpload() {
    const area = document.getElementById('uploadArea');
    const input = document.getElementById('fileInput');
    const browseBtn = document.getElementById('browseFilesBtn');

    if (!area || !input || !browseBtn) return;

    area.addEventListener('dragover', (e) => { e.preventDefault(); area.classList.add('dragover'); });
    area.addEventListener('dragleave', () => area.classList.remove('dragover'));
    area.addEventListener('drop', (e) => {
        e.preventDefault();
        area.classList.remove('dragover');
        handleFiles(e.dataTransfer.files);
    });

    browseBtn.addEventListener('click', (e) => {
        e.stopPropagation();
        if (!checkOrderSelected()) return;
        input.value = '';
        input.click();
    });

    area.addEventListener('click', (e) => {
        if (e.target === browseBtn || browseBtn.contains(e.target)) return;
        if (!checkOrderSelected()) return;
        input.value = '';
        input.click();
    });

    input.addEventListener('change', () => {
        if (input.files.length > 0) handleFiles(input.files);
    });
}

function checkOrderSelected() {
    const select = document.getElementById('validateOrderSelect');
    if (!select.value) {
        select.style.border = '2px solid var(--danger)';
        select.style.boxShadow = '0 0 12px rgba(239,68,68,0.5)';
        select.focus();
        setTimeout(() => { select.style.border = ''; select.style.boxShadow = ''; }, 2000);
        return false;
    }
    return true;
}

async function handleFiles(files) {
    const orderId = document.getElementById('validateOrderSelect').value;
    if (!orderId) { checkOrderSelected(); return; }
    const fileType = document.getElementById('uploadFileType').value;
    const list = document.getElementById('uploadedFilesList');

    for (const file of files) {
        const fd = new FormData();
        fd.append('file', file);
        fd.append('file_type', fileType);
        try {
            const res = await apiUpload(`/api/orders/${orderId}/upload`, fd);
            list.innerHTML += `<div class="uploaded-file"><i class="fas fa-file-circle-check" style="color:var(--success)"></i><span class="file-name">${res.filename}</span><span class="badge badge-pass">${res.file_type}</span></div>`;
        } catch (e) {
            list.innerHTML += `<div class="uploaded-file"><i class="fas fa-file-circle-xmark" style="color:var(--danger)"></i><span class="file-name">${file.name} — ${e.message}</span></div>`;
        }
    }
}

// ══════════════════════════════════
//  AI CHAT
// ══════════════════════════════════
async function sendChat() {
    const input = document.getElementById('chatInput');
    const msg = input.value.trim();
    if (!msg) return;
    input.value = '';

    const container = document.getElementById('chatMessages');
    container.innerHTML += `
        <div class="chat-message user">
            <div class="chat-avatar">${currentUser ? currentUser.full_name.split(' ').map(n => n[0]).join('') : 'U'}</div>
            <div class="chat-bubble">${escapeHtml(msg)}</div>
        </div>`;
    container.scrollTop = container.scrollHeight;

    try {
        const data = await api('/api/chat', { method: 'POST', body: JSON.stringify({ message: msg }) });
        container.innerHTML += `
            <div class="chat-message bot">
                <div class="chat-avatar"><i class="fas fa-shield-halved"></i></div>
                <div class="chat-bubble">${escapeHtml(data.response).replace(/\n/g, '<br>')}</div>
            </div>`;
    } catch (e) {
        container.innerHTML += `
            <div class="chat-message bot">
                <div class="chat-avatar"><i class="fas fa-shield-halved"></i></div>
                <div class="chat-bubble" style="color:var(--danger);">Error: ${e.message}</div>
            </div>`;
    }
    container.scrollTop = container.scrollHeight;
}

// ══════════════════════════════════
//  VOICE
// ══════════════════════════════════
function toggleVoice() {
    const voiceBtn = document.getElementById('voiceBtn');
    if ('webkitSpeechRecognition' in window || 'SpeechRecognition' in window) {
        const Recognition = window.SpeechRecognition || window.webkitSpeechRecognition;
        const recognition = new Recognition();
        recognition.lang = 'en-US';
        recognition.interimResults = false;

        voiceBtn.style.color = 'var(--danger)';
        recognition.start();

        recognition.onresult = (event) => {
            const text = event.results[0][0].transcript;
            document.getElementById('chatInput').value = text;
            voiceBtn.style.color = '';
        };
        recognition.onend = () => { voiceBtn.style.color = ''; };
        recognition.onerror = () => { voiceBtn.style.color = ''; };
    } else {
        alert('Speech recognition not supported in this browser.');
    }
}

// ══════════════════════════════════
//  NEW ORDER
// ══════════════════════════════════
function addNewLine() {
    const container = document.getElementById('newOrderLines');
    const row = document.createElement('div');
    row.className = 'line-item-row';
    row.innerHTML = `
        <input type="text" placeholder="SKU" class="line-sku">
        <input type="text" placeholder="Description" class="line-desc">
        <input type="number" placeholder="Qty" class="line-qty" value="1" min="1">
        <input type="number" placeholder="Unit Price" class="line-price" step="0.01">`;
    container.appendChild(row);
}

async function createOrder(e) {
    e.preventDefault();
    const lines = [];
    document.querySelectorAll('#newOrderLines .line-item-row').forEach((row, i) => {
        const sku = row.querySelector('.line-sku').value.trim();
        const desc = row.querySelector('.line-desc').value.trim();
        const qty = parseFloat(row.querySelector('.line-qty').value) || 1;
        const price = parseFloat(row.querySelector('.line-price').value) || 0;
        if (sku) {
            lines.push({ line_number: i + 1, sku, description: desc, quantity: qty, unit_price: price, line_total: qty * price });
        }
    });

    const subtotal = lines.reduce((s, l) => s + l.line_total, 0);
    const body = {
        order_type: document.getElementById('newOrderType').value,
        customer_name: document.getElementById('newCustomerName').value,
        customer_number: document.getElementById('newCustomerNumber').value,
        po_number: document.getElementById('newPoNumber').value,
        legal_entity: document.getElementById('newLegalEntity').value,
        currency: document.getElementById('newCurrency').value,
        payment_terms: document.getElementById('newPaymentTerms').value,
        incoterms: document.getElementById('newIncoterms').value,
        shipping_address: document.getElementById('newShippingAddr').value,
        billing_address: document.getElementById('newBillingAddr').value,
        subtotal, total_amount: subtotal,
        lines,
    };

    try {
        const result = await api('/api/orders', { method: 'POST', body: JSON.stringify(body) });
        alert(`Order ${result.sales_order_number} created!`);
        document.getElementById('newOrderModal').style.display = 'none';
        document.getElementById('newOrderForm').reset();
        loadOrders();
    } catch (e) { alert('Failed: ' + e.message); }
}

// ══════════════════════════════════
//  HELPERS
// ══════════════════════════════════
function formatCurrency(amount, currency = 'USD') {
    if (amount == null) return '—';
    const symbols = { USD: '$', EUR: '€', JPY: '¥', GBP: '£' };
    const sym = symbols[currency] || currency + ' ';
    return sym + Number(amount).toLocaleString(undefined, { minimumFractionDigits: 2, maximumFractionDigits: 2 });
}

function renderBadge(status) {
    const s = (status || '').toLowerCase().replace(/\s+/g, '');
    const map = {
        pass: 'badge-pass', booked: 'badge-booked', validated: 'badge-validated',
        fail: 'badge-fail', failed: 'badge-fail', rejected: 'badge-rejected',
        warning: 'badge-warning', 'pendingvalidation': 'badge-pending', pending: 'badge-pending',
        draft: 'badge-draft', 'n/a': 'badge-na', na: 'badge-na',
    };
    return `<span class="badge ${map[s] || 'badge-draft'}">${status}</span>`;
}

function renderScore(score) {
    if (score == null || score === 0) return '<span style="color:var(--text-muted);font-size:12px;">—</span>';
    const color = score >= 90 ? 'var(--success)' : score >= 60 ? 'var(--warning)' : 'var(--danger)';
    return `<div class="score-bar"><div class="score-bar-fill" style="width:${score}%;background:${color};"></div></div><span style="font-size:11px;color:${color};">${score}%</span>`;
}

function detailField(label, value) {
    return `<div class="detail-item"><span class="detail-label">${label}</span><span class="detail-value">${value || '—'}</span></div>`;
}

function escapeHtml(text) {
    const div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML;
}

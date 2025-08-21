async function fetchData() {
    const hostname = document.getElementById('hostnameInput').value.trim();
    const url = hostname ? `/process_data/?hostname=${encodeURIComponent(hostname)}` : '/process_data/';
    const res = await fetch(url);
    if (!res.ok) throw new Error('Failed to load data');
    return await res.json();
}

function buildTree(processes) {
    const byPid = new Map();
    const childrenByPid = new Map();
    const pidSet = new Set();

    processes.forEach(p => {
        byPid.set(p.pid, p);
        pidSet.add(p.pid);
    });

    processes.forEach(p => {
        const parent = p.parent_pid;
        if (!childrenByPid.has(parent)) childrenByPid.set(parent, []);
        childrenByPid.get(parent).push(p);
    });

    function renderNode(p) {
        const li = document.createElement('li');
        li.dataset.pid = p.pid;
        const row = document.createElement('div');
        row.className = 'row';
        const children = childrenByPid.get(p.pid) || [];
        const toggle = document.createElement('span');
        toggle.className = 'toggle';
        toggle.textContent = children.length ? '-' : '·';
        toggle.title = children.length ? 'Collapse/Expand' : '';
        row.appendChild(toggle);
        const meta = document.createElement('span');
        meta.innerHTML = `<span class="name">${p.process_name}</span> <span class="pid">(PID ${p.pid}${p.parent_pid ? `, PPID ${p.parent_pid}` : ''})</span> — <span class="cpu">CPU ${p.cpu_usage.toFixed(1)}%</span> · <span class="mem">MEM ${p.memory_usage.toFixed(1)} MB</span>`;
        row.appendChild(meta);
        li.appendChild(row);
        if (children.length) {
          const ul = document.createElement('ul');
          children.forEach(c => ul.appendChild(renderNode(c)));
          li.appendChild(ul);
          toggle.addEventListener('click', () => {
            if (li.classList.contains('collapsed')) {
              li.classList.remove('collapsed'); toggle.textContent = '-';
            } else {
              li.classList.add('collapsed'); toggle.textContent = '+';
            }
          });
        }
        return li;
      }

    const roots = processes.filter(p => !p.parent_pid || !pidSet.has(p.parent_pid));
    const ul = document.getElementById('processTree');
    ul.innerHTML = '';
    roots.forEach(r => ul.appendChild(renderNode(r)));
}

function applySearchFilter() {
  const q = document.getElementById('searchInput').value.toLowerCase().trim();
  const items = document.querySelectorAll('#processTree li');
  items.forEach(li => {
    const text = li.textContent.toLowerCase();
    li.style.display = text.includes(q) ? '' : 'none';
  });
}

function updateStats(processes) {
  const total = processes.length;
  const avgCpu = total ? processes.reduce((a, b) => a + (b.cpu_usage || 0), 0) / total : 0;
  const avgMem = total ? processes.reduce((a, b) => a + (b.memory_usage || 0), 0) / total : 0;
  document.getElementById('totalProcesses').textContent = total;
  document.getElementById('avgCpu').textContent = avgCpu.toFixed(1);
  document.getElementById('avgMem').textContent = avgMem.toFixed(1);
}

function drawBarChart(canvasId, items, valueKey, labelKey, color) {
  const canvas = document.getElementById(canvasId);
  if (!canvas) return;
  
  // Fixed canvas dimensions to prevent resizing
  const width = 400;
  const height = 200;
  canvas.width = width;
  canvas.height = height;
  
  const ctx = canvas.getContext('2d');
  ctx.clearRect(0, 0, width, height);
  
  if (!items || items.length === 0) {
    ctx.fillStyle = '#93a4be';
    ctx.font = '14px sans-serif';
    ctx.textAlign = 'center';
    ctx.fillText('No data available', width/2, height/2);
    return;
  }

  const padding = 24;
  const barGap = 8;
  const barWidth = Math.max(20, ((width - padding * 2) / items.length) - barGap);
  const maxVal = Math.max(1, ...items.map(i => i[valueKey] || 0));
  
  // Background
  ctx.fillStyle = '#0b1220';
  ctx.fillRect(0, 0, width, height);
  
  // Bars
  ctx.fillStyle = color;
  ctx.font = '12px sans-serif';
  ctx.textAlign = 'center';
  
  items.forEach((it, idx) => {
    const val = it[valueKey] || 0;
    const x = padding + idx * (barWidth + barGap);
    const h = Math.max(4, (val / maxVal) * (height - padding * 2 - 30));
    const y = height - padding - h - 30;
    
    // Bar
    ctx.fillRect(x, y, barWidth, h);
    
    // Label below bar
    ctx.fillStyle = '#93a4be';
    ctx.fillText(String(it[labelKey]).slice(0, 6), x + barWidth/2, height - 8);
    
    // Value above bar
    ctx.fillStyle = color;
    ctx.fillText(val.toFixed(1), x + barWidth/2, y - 5);
  });
}

function updateCharts(processes, metric = window.currentMetric || 'cpu') {
  const topCpu = [...processes].sort((a, b) => (b.cpu_usage || 0) - (a.cpu_usage || 0)).slice(0, 10);
  const topMem = [...processes].sort((a, b) => (b.memory_usage || 0) - (a.memory_usage || 0)).slice(0, 10);
  
  // Clear previous chart
  const canvas = document.getElementById('usageChart');
  if (canvas) {
    const ctx = canvas.getContext('2d');
    ctx.clearRect(0, 0, canvas.width, canvas.height);
  }
  
  if (metric === 'cpu') {
    drawBarChart('usageChart', topCpu, 'cpu_usage', 'pid', '#ef4444');
  } else {
    drawBarChart('usageChart', topMem, 'memory_usage', 'pid', '#22c55e');
  }
  const tbody = document.querySelector('#topTable tbody');
  if (tbody) {
    tbody.innerHTML = '';
    const rows = metric === 'cpu' ? topCpu : topMem;
    rows.slice(0, 8).forEach(p => {
      const tr = document.createElement('tr');
      tr.innerHTML = `<td class="mono">${p.pid}</td><td>${p.process_name}</td><td>${p.cpu_usage.toFixed(1)}</td><td>${p.memory_usage.toFixed(1)}</td>`;
      tbody.appendChild(tr);
    });
  }
}

async function refresh() {
  try {
    const data = await fetchData();
    document.getElementById('timestamp').textContent = data.timestamp ? new Date(data.timestamp).toLocaleString() : '';
    buildTree(data.processes || []);
    updateStats(data.processes || []);
    updateCharts(data.processes || [], window.currentMetric);
    applySearchFilter();
  } catch (e) {
    console.error(e);
  }
}

let liveLoopHandle = null;
async function liveLoop() {
  if (!document.getElementById('liveToggle')?.checked) return;
  await refresh();
  liveLoopHandle = setTimeout(liveLoop, 1000);
}

document.addEventListener('DOMContentLoaded', () => {
  document.getElementById('refreshBtn').addEventListener('click', refresh);
  document.getElementById('searchInput').addEventListener('input', applySearchFilter);
  window.currentMetric = 'cpu';
  const cpuBtn = document.getElementById('metricCpu');
  const memBtn = document.getElementById('metricMem');
  if (cpuBtn && memBtn) {
    cpuBtn.addEventListener('click', () => {
      window.currentMetric = 'cpu';
      cpuBtn.classList.add('active');
      memBtn.classList.remove('active');
      refresh();
    });
    memBtn.addEventListener('click', () => {
      window.currentMetric = 'mem';
      memBtn.classList.add('active');
      cpuBtn.classList.remove('active');
      refresh();
    });
  }
  const live = document.getElementById('liveToggle');
  if (live) {
    live.addEventListener('change', () => {
      if (live.checked) {
        if (liveLoopHandle) clearTimeout(liveLoopHandle);
        liveLoop();
      } else if (liveLoopHandle) {
        clearTimeout(liveLoopHandle);
        liveLoopHandle = null;
      }
    });
  }
  liveLoop();
});
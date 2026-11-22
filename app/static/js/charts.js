/**
 * charts.js — MuscleVault AI Chart Configurations
 * High-Contrast Modern Light Theme Architecture
 */

// ─── Shared Chart.js Defaults ─────────────────────────────────
if (typeof Chart !== 'undefined') {
  Chart.defaults.font.family = "'Inter', sans-serif";
  Chart.defaults.color = '#64748B';
}

const COLORS = {
  orange:       '#FF5500',
  orangeBright: '#EA580C',
  orangeLight:  '#F97316',
  orangeDark:   '#C2410C',
  red:          '#DC2626',
  yellow:       '#D97706',
  green:        '#059669',
  charcoal:     '#0F172A',
  grid:         '#E2E8F0',
};

function hexToRgba(hex, alpha) {
  const r = parseInt(hex.slice(1, 3), 16);
  const g = parseInt(hex.slice(3, 5), 16);
  const b = parseInt(hex.slice(5, 7), 16);
  return `rgba(${r},${g},${b},${alpha})`;
}

// ─── Monthly Churn Trend Line Chart (Admin Dashboard) ─────────
function initChurnTrendChart(canvasId, labels, data) {
  const ctx = document.getElementById(canvasId);
  if (!ctx) return;
  return new Chart(ctx, {
    type: 'line',
    data: {
      labels: labels,
      datasets: [{
        label: 'Churn Rate %',
        data: data,
        borderColor: COLORS.orangeBright,
        backgroundColor: hexToRgba(COLORS.orange, 0.12),
        borderWidth: 2.5,
        pointBackgroundColor: COLORS.orangeBright,
        pointBorderColor: '#FFFFFF',
        pointBorderWidth: 2,
        pointRadius: 5,
        pointHoverRadius: 8,
        pointHoverBackgroundColor: '#FFFFFF',
        pointHoverBorderColor: COLORS.orangeBright,
        fill: true,
        tension: 0.35,
      }]
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      interaction: { mode: 'index', intersect: false },
      plugins: {
        legend: { display: false },
        tooltip: {
          backgroundColor: '#0F172A',
          borderColor: COLORS.orangeBright,
          borderWidth: 1,
          titleColor: '#FFFFFF',
          bodyColor: '#FFA04D',
          padding: 10,
          boxPadding: 4,
          callbacks: {
            label: ctx => ` Churn Rate: ${ctx.parsed.y}%`
          }
        }
      },
      scales: {
        x: {
          grid: { color: COLORS.grid },
          ticks: { color: '#64748B', font: { size: 11 } }
        },
        y: {
          grid: { color: COLORS.grid },
          ticks: {
            color: '#64748B',
            font: { size: 11 },
            callback: v => v + '%'
          },
          beginAtZero: true,
        }
      }
    }
  });
}

// ─── Risk Level Doughnut Chart ─────────────────────────────────
function initRiskDoughnutChart(canvasId, high, medium, low) {
  const ctx = document.getElementById(canvasId);
  if (!ctx) return;
  return new Chart(ctx, {
    type: 'doughnut',
    data: {
      labels: ['High Risk', 'Medium Risk', 'Low Risk'],
      datasets: [{
        data: [high, medium, low],
        backgroundColor: [
          hexToRgba(COLORS.red, 0.9),
          hexToRgba(COLORS.yellow, 0.9),
          hexToRgba(COLORS.green, 0.85),
        ],
        borderColor: ['#FFFFFF', '#FFFFFF', '#FFFFFF'],
        borderWidth: 3,
        hoverOffset: 6,
      }]
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      cutout: '72%',
      plugins: {
        legend: {
          position: 'bottom',
          labels: {
            color: '#475569',
            padding: 16,
            font: { size: 12, weight: 600 },
            usePointStyle: true,
            pointStyleWidth: 10,
          }
        },
        tooltip: {
          backgroundColor: '#0F172A',
          borderColor: 'rgba(234, 88, 12, 0.4)',
          borderWidth: 1,
          titleColor: '#FFFFFF',
          bodyColor: '#E2E8F0',
        }
      }
    }
  });
}

// ─── Member Attendance Bar Chart (Admin Detail View) ──────────
function initAttendanceBarChart(canvasId, labels, data) {
  const ctx = document.getElementById(canvasId);
  if (!ctx) return;
  return new Chart(ctx, {
    type: 'bar',
    data: {
      labels: labels,
      datasets: [{
        label: 'Check-ins',
        data: data,
        backgroundColor: data.map(v =>
          v === 0 ? hexToRgba(COLORS.red, 0.25) :
          v >= 3  ? hexToRgba(COLORS.orangeBright, 0.85) :
                    hexToRgba(COLORS.orange, 0.6)
        ),
        borderColor: data.map(v =>
          v === 0 ? COLORS.red :
          v >= 3  ? COLORS.orangeBright :
                    COLORS.orange
        ),
        borderWidth: 1.5,
        borderRadius: 4,
        borderSkipped: false,
      }]
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      plugins: {
        legend: { display: false },
        tooltip: {
          backgroundColor: '#0F172A',
          borderColor: COLORS.orangeBright,
          borderWidth: 1,
          callbacks: {
            label: ctx => ` ${ctx.parsed.y} visit${ctx.parsed.y !== 1 ? 's' : ''}`
          }
        }
      },
      scales: {
        x: { grid: { display: false }, ticks: { color: '#64748B', font: { size: 10 } } },
        y: {
          grid: { color: COLORS.grid },
          ticks: { color: '#64748B', stepSize: 1 },
          beginAtZero: true,
          max: 7,
        }
      }
    }
  });
}

// ─── Peak Hours Bar Chart (Analytics) ─────────────────────────
function initPeakHoursChart(canvasId, labels, data) {
  const ctx = document.getElementById(canvasId);
  if (!ctx) return;
  const maxVal = Math.max(...data);
  return new Chart(ctx, {
    type: 'bar',
    data: {
      labels: labels,
      datasets: [{
        label: 'Check-ins',
        data: data,
        backgroundColor: data.map(v =>
          v === maxVal ? hexToRgba(COLORS.orangeBright, 0.9) : hexToRgba(COLORS.orange, 0.45)
        ),
        borderColor: data.map(v =>
          v === maxVal ? COLORS.orangeBright : hexToRgba(COLORS.orange, 0.6)
        ),
        borderWidth: 1,
        borderRadius: 5,
        borderSkipped: false,
      }]
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      plugins: {
        legend: { display: false },
        tooltip: {
          backgroundColor: '#0F172A',
          borderColor: COLORS.orangeBright,
          borderWidth: 1,
        }
      },
      scales: {
        x: { grid: { display: false }, ticks: { color: '#64748B', font: { size: 11 } } },
        y: { grid: { color: COLORS.grid }, ticks: { color: '#64748B' }, beginAtZero: true }
      }
    }
  });
}

// ─── Day of Week Chart ─────────────────────────────────────────
function initDayOfWeekChart(canvasId, labels, data) {
  const ctx = document.getElementById(canvasId);
  if (!ctx) return;
  return new Chart(ctx, {
    type: 'bar',
    data: {
      labels: labels,
      datasets: [{
        label: 'Visits',
        data: data,
        backgroundColor: [
          hexToRgba(COLORS.orange, 0.55),
          hexToRgba(COLORS.orange, 0.65),
          hexToRgba(COLORS.orange, 0.75),
          hexToRgba(COLORS.orangeBright, 0.85),
          hexToRgba(COLORS.orangeBright, 0.95),
          hexToRgba(COLORS.orange, 0.7),
          hexToRgba(COLORS.orange, 0.5),
        ],
        borderColor: COLORS.orange,
        borderWidth: 1,
        borderRadius: 6,
        borderSkipped: false,
      }]
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      plugins: { legend: { display: false } },
      scales: {
        x: { grid: { display: false }, ticks: { color: '#64748B' } },
        y: { grid: { color: COLORS.grid }, ticks: { color: '#64748B' }, beginAtZero: true }
      }
    }
  });
}

// ─── Plan-wise Churn Comparison (Analytics) ───────────────────
function initPlanChurnChart(canvasId, labels, churnPcts) {
  const ctx = document.getElementById(canvasId);
  if (!ctx) return;
  return new Chart(ctx, {
    type: 'bar',
    data: {
      labels: labels,
      datasets: [{
        label: 'Churn Rate %',
        data: churnPcts,
        backgroundColor: [
          hexToRgba(COLORS.orange, 0.7),
          hexToRgba(COLORS.orangeBright, 0.85),
          hexToRgba(COLORS.orangeLight, 0.7),
        ],
        borderColor: COLORS.orange,
        borderWidth: 1,
        borderRadius: 8,
        borderSkipped: false,
      }]
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      plugins: {
        legend: { display: false },
        tooltip: {
          backgroundColor: '#0F172A',
          borderColor: COLORS.orangeBright,
          borderWidth: 1,
          callbacks: { label: ctx => ` Churn: ${ctx.parsed.y}%` }
        }
      },
      scales: {
        x: { grid: { display: false }, ticks: { color: '#64748B' } },
        y: {
          grid: { color: COLORS.grid },
          ticks: { color: '#64748B', callback: v => v + '%' },
          beginAtZero: true,
        }
      }
    }
  });
}

// ─── Member Monthly Visits Chart ───────────────────────────────
function initMemberVisitsChart(canvasId, labels, data) {
  const ctx = document.getElementById(canvasId);
  if (!ctx) return;
  return new Chart(ctx, {
    type: 'line',
    data: {
      labels: labels,
      datasets: [{
        label: 'Visits',
        data: data,
        borderColor: COLORS.orangeBright,
        backgroundColor: hexToRgba(COLORS.orange, 0.12),
        borderWidth: 2.5,
        pointBackgroundColor: COLORS.orangeBright,
        pointBorderColor: '#FFFFFF',
        pointBorderWidth: 2,
        pointRadius: 5,
        fill: true,
        tension: 0.35,
      }]
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      plugins: {
        legend: { display: false },
        tooltip: {
          backgroundColor: '#0F172A',
          borderColor: COLORS.orangeBright,
          borderWidth: 1,
          callbacks: {
            label: ctx => ` ${ctx.parsed.y} visit${ctx.parsed.y !== 1 ? 's' : ''}`
          }
        }
      },
      scales: {
        x: { grid: { color: COLORS.grid }, ticks: { color: '#64748B', font: { size: 11 } } },
        y: {
          grid: { color: COLORS.grid },
          ticks: { color: '#64748B', stepSize: 1 },
          beginAtZero: true,
        }
      }
    }
  });
}

// ─── Confetti Animation (Neon Orange Athletic Theme) ─────────── 
function triggerConfetti() {
  const colors = ['#FF5500', '#FF7700', '#FFA04D', '#EA580C', '#FF3D00'];
  for (let i = 0; i < 50; i++) {
    setTimeout(() => {
      const el = document.createElement('div');
      el.className = 'confetti-piece';
      el.style.cssText = `
        position: fixed;
        z-index: 10000;
        pointer-events: none;
        left: ${Math.random() * 100}vw;
        top: -10px;
        background: ${colors[Math.floor(Math.random() * colors.length)]};
        width: ${6 + Math.random() * 6}px;
        height: ${6 + Math.random() * 6}px;
        animation: confettiFall ${2 + Math.random() * 2}s linear forwards;
        box-shadow: 0 0 8px ${colors[Math.floor(Math.random() * colors.length)]};
        border-radius: ${Math.random() > 0.5 ? '50%' : '2px'};
      `;
      document.body.appendChild(el);
      setTimeout(() => el.remove(), 4000);
    }, i * 30);
  }
}

// Auto-dismiss flash messages after 5 seconds
document.addEventListener('DOMContentLoaded', () => {
  const alerts = document.querySelectorAll('.flash-alert');
  alerts.forEach((alert, i) => {
    setTimeout(() => {
      alert.style.transition = 'opacity 0.4s, transform 0.4s';
      alert.style.opacity = '0';
      alert.style.transform = 'translateX(20px)';
      setTimeout(() => alert.remove(), 400);
    }, 4000 + i * 500);

    alert.addEventListener('click', () => {
      alert.style.opacity = '0';
      setTimeout(() => alert.remove(), 300);
    });
  });

  // Trigger confetti if checkin success
  if (document.body.dataset.checkinSuccess === 'true') {
    triggerConfetti();
  }
});

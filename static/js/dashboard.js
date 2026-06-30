/**
 * GrowthPilot AI — Dashboard Charts
 * ==================================
 * Theme-matching data visualizations using ApexCharts and Chart.js.
 */

document.addEventListener('DOMContentLoaded', () => {
    // Check if charts containers exist before initializing
    if (document.getElementById('campaignPerformanceChart')) {
        initCampaignPerformanceChart();
    }
    if (document.getElementById('revenueTrendChart')) {
        initRevenueTrendChart();
    }
    if (document.getElementById('conversionFunnelChart')) {
        initConversionFunnelChart();
    }
    if (document.getElementById('trafficSourcesChart')) {
        initTrafficSourcesChart();
    }
});

/* ── Campaign Performance (ApexCharts Line/Area) ────────────────── */
function initCampaignPerformanceChart() {
    const options = {
        series: [{
            name: 'Conversions',
            data: [310, 400, 280, 510, 420, 1090, 1000]
        }, {
            name: 'Clicks',
            data: [1100, 3200, 4500, 3200, 3400, 5200, 4100]
        }],
        chart: {
            height: 350,
            type: 'area',
            background: 'transparent',
            foreColor: '#94a3b8',
            toolbar: { show: false }
        },
        colors: ['#4f46e5', '#10b981'],
        dataLabels: { enabled: false },
        stroke: { curve: 'smooth', width: 3 },
        fill: {
            type: 'gradient',
            gradient: {
                shadeIntensity: 1,
                opacityFrom: 0.45,
                opacityTo: 0.05,
                stops: [0, 90, 100]
            }
        },
        grid: {
            borderColor: 'rgba(255, 255, 255, 0.05)',
            xaxis: { lines: { show: true } }
        },
        xaxis: {
            categories: ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul'],
            axisBorder: { show: false },
            axisTicks: { show: false }
        },
        yaxis: {
            labels: {
                formatter: function (value) { return value >= 1000 ? (value/1000).toFixed(1) + 'k' : value; }
            }
        },
        tooltip: {
            theme: 'dark',
            x: { show: true }
        },
        legend: {
            position: 'top',
            horizontalAlign: 'right',
            offsetY: -10
        }
    };

    const chart = new ApexCharts(document.querySelector("#campaignPerformanceChart"), options);
    chart.render();
}

/* ── Revenue Trend Chart (Chart.js Bar) ─────────────────────────── */
function initRevenueTrendChart() {
    const ctx = document.getElementById('revenueTrendChart').getContext('2d');
    
    // Gradient fill
    const gradient = ctx.createLinearGradient(0, 0, 0, 300);
    gradient.addColorStop(0, 'rgba(124, 58, 237, 0.8)');
    gradient.addColorStop(1, 'rgba(124, 58, 237, 0.1)');

    new Chart(ctx, {
        type: 'bar',
        data: {
            labels: ['Q1', 'Q2', 'Q3', 'Q4', 'Q1-26', 'Q2-26'],
            datasets: [{
                label: 'Revenue ($)',
                data: [12000, 19000, 32000, 48000, 38000, 56000],
                backgroundColor: gradient,
                borderColor: '#7c3aed',
                borderWidth: 1,
                borderRadius: 6,
                borderSkipped: false,
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                legend: { display: false },
                tooltip: {
                    backgroundColor: '#152238',
                    titleColor: '#f1f5f9',
                    bodyColor: '#94a3b8',
                    borderColor: 'rgba(255, 255, 255, 0.08)',
                    borderWidth: 1
                }
            },
            scales: {
                x: {
                    grid: { display: false },
                    ticks: { color: '#94a3b8' }
                },
                y: {
                    grid: { color: 'rgba(255, 255, 255, 0.05)' },
                    ticks: {
                        color: '#94a3b8',
                        callback: function(value) { return '$' + (value/1000) + 'k'; }
                    }
                }
            }
        }
    });
}

/* ── Conversion Funnel (ApexCharts Horizontal Funnel Bar) ───────── */
function initConversionFunnelChart() {
    const options = {
        series: [{
            name: 'Users',
            data: [1380, 1100, 990, 880, 540, 250]
        }],
        chart: {
            type: 'bar',
            height: 350,
            background: 'transparent',
            foreColor: '#94a3b8',
            toolbar: { show: false }
        },
        plotOptions: {
            bar: {
                borderRadius: 4,
                horizontal: true,
                barHeight: '60%',
                distributed: true,
                isFunnel: true,
            },
        },
        colors: [
            '#6366f1',
            '#4f46e5',
            '#4338ca',
            '#3730a3',
            '#312e81',
            '#1e1b4b'
        ],
        dataLabels: {
            enabled: true,
            formatter: function (val, opt) { return opt.w.globals.labels[opt.dataPointIndex] + ': ' + val; },
            dropShadow: { enabled: true }
        },
        grid: {
            borderColor: 'rgba(255, 255, 255, 0.05)',
            xaxis: { lines: { show: true } }
        },
        xaxis: {
            categories: ['Impressions', 'Clicks', 'Downloads', 'Signups', 'Active', 'Purchased'],
        },
        legend: { show: false },
        tooltip: {
            theme: 'dark',
            x: { show: false }
        }
    };

    const chart = new ApexCharts(document.querySelector("#conversionFunnelChart"), options);
    chart.render();
}

/* ── Traffic Sources (Chart.js Donut) ─────────────────────────────── */
function initTrafficSourcesChart() {
    const ctx = document.getElementById('trafficSourcesChart').getContext('2d');
    new Chart(ctx, {
        type: 'doughnut',
        data: {
            labels: ['Organic Search', 'Paid Ads', 'Social Media', 'Email', 'Referrals'],
            datasets: [{
                data: [35, 25, 20, 12, 8],
                backgroundColor: [
                    '#4f46e5',
                    '#10b981',
                    '#3b82f6',
                    '#f59e0b',
                    '#ef4444'
                ],
                borderWidth: 0,
                hoverOffset: 4
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                legend: {
                    position: 'right',
                    labels: {
                        color: '#94a3b8',
                        font: { size: 12 },
                        padding: 15
                    }
                },
                tooltip: {
                    backgroundColor: '#152238',
                    titleColor: '#f1f5f9',
                    bodyColor: '#94a3b8',
                    borderColor: 'rgba(255, 255, 255, 0.08)',
                    borderWidth: 1
                }
            },
            cutout: '70%'
        }
    });
}

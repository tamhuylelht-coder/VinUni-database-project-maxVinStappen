'use strict';

// Table search and sorting
for (const panel of document.querySelectorAll('.panel:has(table)')) {
	const body = panel.querySelector('tbody');
	const rows = Array.from(body.rows);
	const filter = panel.querySelector('.filter');
	filter.addEventListener('input', () => {
		const term = filter.value.toLocaleLowerCase().trim();
		for (const row of rows) row.hidden = !row.textContent.toLocaleLowerCase().includes(term);
		panel.querySelector('.empty').hidden = rows.some(row => !row.hidden);
	});
	panel.querySelectorAll('.sort').forEach((button, col) => {
		button.addEventListener('click', () => {
			const header = button.parentElement;
			const reverse = header.getAttribute('aria-sort') === 'ascending';
			panel.querySelectorAll('th').forEach(th => th.removeAttribute('aria-sort'));
			header.setAttribute('aria-sort', reverse ? 'descending' : 'ascending');
			rows.sort((a, b) => {
				const cell = row => row.cells[col].querySelector('[data-amount]')?.dataset.amount ?? row.cells[col].textContent.trim();
				const x = cell(a), y = cell(b);
				const diff = Number(x) - Number(y);
				return (reverse ? -1 : 1) * (Number.isNaN(diff) ? x.localeCompare(y, undefined, {numeric:true}) : diff);
			});
			body.append(...rows);
		});
	});
}

// Action confirmation
for (const form of document.querySelectorAll('form[data-confirm]')) {
	form.addEventListener('submit', event => {
		if (!window.confirm(form.dataset.confirm)) event.preventDefault();
	});
}

// Chart data
const series = {
	points: [['Points', 'total_points', '#244686']],
	cap: [['Spent', 'spent', '#ef603c'], ['Cap', 'cost_cap_amount', '#244686']],
	pit: [['Average pit stop (ms)', 'avg_pit_ms', '#0c8277']]
};

// Bar charts
for (const canvas of document.querySelectorAll('canvas[data-chart]')) {
	const rows = JSON.parse(canvas.closest('.chart').querySelector('script').textContent);
	const datasets = series[canvas.dataset.chart].map(([label, field, color]) => ({
		label, data: rows.map(row => Number(row[field])), backgroundColor: color,
		borderRadius: 4, maxBarThickness: 54
	}));
	new Chart(canvas, {
		type: 'bar', data: { labels: rows.map(row => row.team_name), datasets },
		options: {
			animation: false, maintainAspectRatio: false,
			plugins: {legend: {display: datasets.length > 1, position:'bottom'}},
			scales: {x: {grid:{display:false}}, y: {beginAtZero:true, grid:{color:'#edf0f6'}}}
		}
	});
}

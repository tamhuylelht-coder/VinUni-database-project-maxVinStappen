'use strict';

// Sort and search the entire table before paging. Keep the server order until requested.
const collator = new Intl.Collator('en', { numeric: true, sensitivity: 'base' });
for (const panel of document.querySelectorAll('.grid')) {
	const body = panel.querySelector('tbody');
	const filter = panel.querySelector('.filter');
	if (!filter) continue;
	const rows = Array.from(body.rows, row => ({
		row, text: row.textContent.toLocaleLowerCase().replace(/\s+/g, ' '),
		values: Array.from(row.cells, cell => cell.querySelector('[data-amount]')?.dataset.amount ?? cell.textContent.trim())
	}));
	const switches = panel.querySelector('.switches');
	const pager = panel.querySelector('.pager');
	const [prev, next] = pager.querySelectorAll('button');
	const size = 25;
	let offset = 0;
	function display(start = 0) {
		const term = filter.value.toLocaleLowerCase().trim();
		const state = switches?.querySelector('[aria-pressed=true]').dataset.state;
		const hits = rows.filter(({row, text}) => text.includes(term) &&
			(!state || state === 'all' || row.dataset.status === state));
		offset = start;
		const last = Math.min(start + size, hits.length);
		const visible = new Set(hits.slice(start, last));
		for (const item of rows) item.row.hidden = !visible.has(item);
		pager.hidden = hits.length <= size;
		prev.disabled = start === 0;
		next.disabled = last === hits.length;
		const range = (start + 1) + '–' + last + ' of ' + hits.length;
		pager.querySelector('span').textContent = range;
		panel.querySelector('.empty').hidden = hits.length > 0;
		panel.querySelector('[role=status]').textContent = hits.length ?
			'Showing ' + range + ' records' : 'No matching records';
	}
	function move(start) {
		display(start);
		panel.querySelector('.table-responsive').focus();
	}
	prev.addEventListener('click', () => move(offset - size));
	next.addEventListener('click', () => move(offset + size));
	filter.addEventListener('input', () => display());
	if (switches) {
		switches.hidden = false;
		for (const button of switches.children) {
			button.addEventListener('click', () => {
				for (const item of switches.children) item.setAttribute('aria-pressed', item === button);
				display();
			});
		}
	}
	panel.querySelectorAll('.sort').forEach((button, col) => {
		button.addEventListener('click', () => {
			const header = button.parentElement;
			const reverse = header.getAttribute('aria-sort') === 'ascending';
			panel.querySelectorAll('th').forEach(th => th.removeAttribute('aria-sort'));
			header.setAttribute('aria-sort', reverse ? 'descending' : 'ascending');
			rows.sort((a,b) => {
				const x = a.values[col], y = b.values[col];
				if (x === '—' || y === '—') return (x === '—') - (y === '—');
				const diff = Number(x) - Number(y);
				return (reverse ? -1 : 1) * (Number.isNaN(diff) ? collator.compare(x,y) : diff);
			});
			body.append(...rows.map(entry => entry.row));
			display();
		});
	});
	display();
}

// Guard irreversible actions and prevent duplicate submissions without dropping submitter values.
for (const form of document.forms) {
	form.addEventListener('submit', event => {
		if (form.ariaBusy === 'true' || (form.dataset.confirm && !window.confirm(form.dataset.confirm))) {
			event.preventDefault();
			return;
		}
		form.ariaBusy = 'true';
	});
}
window.addEventListener('pageshow', () => {
	for (const form of document.forms) form.removeAttribute('aria-busy');
});

// Preserve all qualifying and timing values when correcting an existing result.
const result = document.querySelector('#result-entry');
if (result) {
	const saved = JSON.parse(document.querySelector('#saved-results').textContent);
	const fields = result.elements;
	const checkFinish = () => {
		fields.total_time_ms.required = fields.laps_completed.required = fields.status.value === 'finished';
	};
	fields.status.addEventListener('change', checkFinish);
	fields.driver_id.addEventListener('change', () => {
		const entry = saved.find(row => String(row.driver_id) === fields.driver_id.value);
		for (const key of ['team_id','grid_pos','total_time_ms','laps_completed','quali_time_ms','quali_pos','status']) {
			fields[key].value = entry?.[key] ?? (key === 'status' ? 'finished' : '');
		}
		result.querySelector('[role=status]').textContent = entry ?
			'Editing ' + entry.driver_name + '’s existing result. Saving replaces it.' : 'Enter a new result.';
		checkFinish();
	});
	checkFinish();
}

// Only managers belong to a team.
const account = document.querySelector('form[data-account]');
if (account) {
	const {role, team_id: team} = account.elements;
	const updateTeam = () => {
		team.required = role.value === 'manager';
		team.disabled = !team.required;
		if (team.disabled) team.value = '';
	};
	role.addEventListener('change', updateTeam);
	updateTeam();
}

// Timing graphics. Labels stay visible without hovering over a bar.
const theme = getComputedStyle(document.documentElement);
const token = name => theme.getPropertyValue('--' + name).trim();
const reduce = window.matchMedia('(prefers-reduced-motion: reduce)');
const number = new Intl.NumberFormat('en', {maximumFractionDigits: 2});
function drawChart(canvas) {
	const kind = canvas.dataset.chart;
	const rows = JSON.parse(canvas.closest('.chart').querySelector('script').textContent);
	const cap = kind === 'cap';
	const points = kind === 'points';
	const colors = rows.map(row => token('team-' + (row.team_id % 10)));
	const series = cap ? [['Spent','spent',token('team-1')],['Cap','cost_cap_amount',token('team-2')]]
		: [[points ? 'Points' : 'Average (ms)',points ? 'total_points' : 'avg_pit_ms',colors]];
	const datasets = series.map(([label, field, backgroundColor]) => ({
		label, backgroundColor, data: rows.map(row => Number(row[field])),
		borderSkipped: false, borderRadius: 2, barThickness: cap ? 12 : 9
	}));
	const height = cap ? 62 : points ? 57 : 47;
	canvas.parentElement.style.height = (height * rows.length + (cap ? 70 : 0)) + 'px';
	const labels = {
		id: 'timingLabels',
		afterDatasetsDraw(chart) {
			if (cap) return;
			const {ctx, chartArea: area} = chart;
			ctx.save();
			ctx.fillStyle = token('text');
			chart.getDatasetMeta(0).data.forEach((bar,i) => {
				const score = number.format(datasets[0].data[i]) + (points ? '' : ' ms');
				ctx.textAlign = 'right';
				ctx.font = '700 15px Inter, sans-serif';
				ctx.fillText(score, area.right, bar.y - 14);
				const room = area.width - ctx.measureText(score).width - 14;
				ctx.textAlign = 'left';
				ctx.font = '550 14px Inter, sans-serif';
				ctx.fillText(rows[i].team_name, area.left, bar.y - 14, room);
			});
			ctx.restore();
		}
	};
	const chart = new Chart(canvas, {
		type: 'bar', plugins: [labels],
		data: {labels: rows.map(row => row.team_name), datasets},
		options: {
			indexAxis: 'y', maintainAspectRatio: false, layout: {padding: {top: cap ? 0 : 10}},
			animation: reduce.matches || !cap ? false : {duration: 260, easing: 'easeOutQuart'},
			plugins: {
				legend: {display: cap, position:'bottom',labels:{color:token('text'),boxWidth:12}},
				tooltip: {enabled:cap}
			},
			scales: {
				x: {beginAtZero:true, display:cap, grid:{color:token('line')},
					ticks:{color:token('muted'),format:{notation:'compact'},maxTicksLimit:4}},
				y: {display:cap, grid:{display:false},ticks:{color:token('text'),autoSkip:false}}
			}
		}
	});
	if (!points) return;
	const competitors = document.querySelectorAll('.standings tr[data-team]');
	function highlight(id) {
		for (const row of competitors) row.classList.toggle('match', row.dataset.team === id);
		datasets[0].backgroundColor = colors.map((color,i) =>
			!id || String(rows[i].team_id) === id ? color : color + '66');
		chart.update('none');
	}
	// A unique search match gives keyboard and touch users the same team comparison.
	function searchTeam() {
		const search = document.activeElement;
		if (!search?.matches('.standings .filter') || !search.value.trim()) return null;
		const matches = search.closest('.grid').querySelectorAll('tr[data-team]:not([hidden])');
		return matches.length === 1 ? matches[0].dataset.team : null;
	}
	for (const search of document.querySelectorAll('.standings .filter')) {
		for (const event of ['input','focus','blur']) {
			search.addEventListener(event, () => highlight(searchTeam()));
		}
	}
	for (const row of competitors) {
		row.addEventListener('pointerenter', () => highlight(row.dataset.team));
		row.addEventListener('pointerleave', () => highlight(searchTeam()));
	}
}
if (window.Chart) {
	document.fonts.ready.then(() => document.querySelectorAll('[data-chart]').forEach(drawChart));
}

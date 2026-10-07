import type { ToolCallTraceEntry } from '../../../api/runs';

export type StepView =
	| {
			kind: 'search';
			query: string;
			resultCount: number | null;
			invalid: boolean;
	  }
	| {
			kind: 'read';
			url: string;
			host: string;
			status: string | null;
			chars: number | null;
	  }
	| { kind: 'finish'; forced: boolean }
	| { kind: 'other'; label: string; detail: string };

function hostOf(url: string): string {
	try {
		return new URL(url).hostname.replace(/^www\./, '');
	} catch {
		return url;
	}
}

export function describeStep(entry: ToolCallTraceEntry): StepView {
	const summary = entry.result_summary ?? '';

	if (entry.tool === 'search') {
		const query = typeof entry.args.query === 'string' ? entry.args.query : '';
		const count = summary.match(/^(\d+) result/);

		return {
			kind: 'search',
			query,
			resultCount: count ? Number(count[1]) : null,
			invalid: !query.trim() || summary.startsWith('invalid'),
		};
	}

	if (entry.tool === 'fetch') {
		const url = typeof entry.args.url === 'string' ? entry.args.url : '';
		const parsed = summary.match(/->\s*(\w+)\s*\((\d+) chars\)/);

		return {
			kind: 'read',
			url,
			host: hostOf(url),
			status: parsed ? parsed[1] : null,
			chars: parsed ? Number(parsed[2]) : null,
		};
	}

	if (entry.tool === 'finish_research') {
		return { kind: 'finish', forced: summary.includes('forced') };
	}

	return { kind: 'other', label: entry.tool, detail: summary };
}

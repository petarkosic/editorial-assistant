import type { StepperStep } from '../ui';

export interface Step {
	id: 'scout' | 'research' | 'synthesis';
	title: string;
	body: string;
	tag: string;
}

export const STEPS: Step[] = [
	{
		id: 'scout',
		title: 'Scout',
		body: 'Scans Google News for top stories, a category or your own search, then scores each headline for importance and explains why.',
		tag: 'Output: ranked headlines',
	},
	{
		id: 'research',
		title: 'Research',
		body: 'You pick the stories. The agent searches, reads sources and returns key facts, open questions and fact-check flags.',
		tag: 'Gate: you approve the brief',
	},
	{
		id: 'synthesis',
		title: 'Synthesis',
		body: 'Writes a neutral, sourced article from the approved brief. Edit it in place, approve it, or download it as Markdown.',
		tag: 'Gate: you approve the draft',
	},
];

/** The same three stages, in the shape the shared Stepper wants. */
export const STAGES: StepperStep[] = STEPS.map((s) => ({
	id: s.id,
	label: s.title,
}));

/** How long the hero preview stays on each stage. */
export const STAGE_MS = 5000;

export interface Feature {
	id: 'gates' | 'scores' | 'sources' | 'flags' | 'edit' | 'background';
	title: string;
	body: string;
	/** SVG path data for the large corner icon. */
	icon: string[];
}

export const FEATURES: Feature[] = [
	{
		id: 'gates',
		title: 'Human approval gates',
		body: 'Research and draft each wait for your sign-off. Reject, then reconsider later.',
		icon: ['M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z', 'M9 12l2 2 4-4'],
	},
	{
		id: 'scores',
		title: 'LLM-as-judge scorecards',
		body: 'Every stage is scored on named criteria with reasoning, strengths and weaknesses.',
		icon: ['M18 20V10', 'M12 20V4', 'M6 20v-6'],
	},
	{
		id: 'sources',
		title: 'Sources you can check',
		body: 'Drafts cite only pages the agent actually read, and the full research trail is visible.',
		icon: [
			'M10 13a5 5 0 0 0 7.54.54l3-3a5 5 0 0 0-7.07-7.07l-1.72 1.71',
			'M14 11a5 5 0 0 0-7.54-.54l-3 3a5 5 0 0 0 7.07 7.07l1.71-1.71',
		],
	},
	{
		id: 'flags',
		title: 'Fact-check flags',
		body: 'Conflicts between sources and unanswered questions are surfaced, not hidden.',
		icon: [
			'M4 15s1-1 4-1 5 2 8 2 4-1 4-1V3s-1 1-4 1-5-2-8-2-4 1-4 1z',
			'M4 22v-7',
		],
	},
	{
		id: 'edit',
		title: 'Edit before you approve',
		body: 'Tweak headline, lede, body and citations inline. Edited drafts are marked.',
		icon: [
			'M12 20h9',
			'M16.5 3.5a2.12 2.12 0 0 1 3 3L7 19l-4 1 1-4 12.5-12.5z',
		],
	},
	{
		id: 'background',
		title: 'Runs in the background',
		body: 'Start several stories at once and come back when they are ready.',
		icon: ['M12 2a10 10 0 1 0 0 20 10 10 0 0 0 0-20z', 'M12 6v6l4 2'],
	},
];

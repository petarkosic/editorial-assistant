import type { IconName, StepperStep } from '../ui';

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
	/** Which registry icon to draw large in the card corner. */
	icon: IconName;
}

export const FEATURES: Feature[] = [
	{
		id: 'gates',
		title: 'Human approval gates',
		body: 'Research and draft each wait for your sign-off. Reject, then reconsider later.',
		icon: 'shieldCheck',
	},
	{
		id: 'scores',
		title: 'LLM-as-judge scorecards',
		body: 'Every stage is scored on named criteria with reasoning, strengths and weaknesses.',
		icon: 'barChart',
	},
	{
		id: 'sources',
		title: 'Sources you can check',
		body: 'Drafts cite only pages the agent actually read, and the full research trail is visible.',
		icon: 'link',
	},
	{
		id: 'flags',
		title: 'Fact-check flags',
		body: 'Conflicts between sources and unanswered questions are surfaced, not hidden.',
		icon: 'flag',
	},
	{
		id: 'edit',
		title: 'Edit before you approve',
		body: 'Tweak headline, lede, body and citations inline. Edited drafts are marked.',
		icon: 'pencil',
	},
	{
		id: 'background',
		title: 'Runs in the background',
		body: 'Start several stories at once and come back when they are ready.',
		icon: 'clock',
	},
];

import { useState } from 'react';
import type { StoryDetail } from '../../../api/runs';
import { ApiError } from '../../../api/types';
import {
	Badge,
	Button,
	ElapsedTime,
	Icon,
	ProgressLine,
	Stepper,
	type StepperStep,
} from '../../ui';
import {
	useApproveStory,
	useReconsiderStory,
	useReevaluateStory,
	useRetryStory,
	useSelectStories,
	useStory,
} from '../../../queries/runs';
import { SYNTHESIZING_MESSAGES } from '../../../lib/progressMessages';
import { DraftSection } from '../DraftSection/DraftSection';
import { ResearchTrail } from '../ResearchTrail/ResearchTrail';
import { findingTitle, scoreTone } from '../run-helpers';
import styles from './StoryPanel.module.css';

const STEPS: StepperStep[] = [
	{ id: 'scout', label: 'Scout' },
	{ id: 'research', label: 'Research' },
	{ id: 'synthesis', label: 'Synthesis' },
];

function stepperFor(story: StoryDetail): {
	stepId: string;
	outcome?: 'success' | 'danger';
} {
	switch (story.status) {
		case 'pending':
			return { stepId: 'scout' };
		case 'synthesizing':
		case 'draft_ready':
			return { stepId: 'synthesis' };
		case 'approved':
			return { stepId: 'synthesis', outcome: 'success' };
		case 'rejected':
			// Only a draft or a research brief can be rejected: the one that exists
			// tells us which stage it was.
			return {
				stepId: story.article_draft ? 'synthesis' : 'research',
				outcome: 'danger',
			};
		case 'failed':
			return {
				stepId: story.research_brief ? 'synthesis' : 'research',
				outcome: 'danger',
			};
		default:
			return { stepId: 'research' };
	}
}

export function StoryPanel({
	runId,
	storyId,
	onDirtyChange,
}: {
	runId: string;
	storyId: string;
	onDirtyChange?: (dirty: boolean) => void;
}) {
	const {
		data: story,
		isLoading,
		dataUpdatedAt,
		isRefetchError,
		isFetching,
		refetch,
	} = useStory(runId, storyId);
	const approve = useApproveStory(runId, storyId);
	const retry = useRetryStory(runId, storyId);
	const reconsider = useReconsiderStory(runId, storyId);
	const reevaluate = useReevaluateStory(runId, storyId);
	const selectOne = useSelectStories(runId);
	const [scorecardOpen, setScorecardOpen] = useState(false);

	if (isLoading || !story) {
		return <div className={styles.panel}>Loading…</div>;
	}

	const stepper = stepperFor(story);
	const toolCalls = story.research_trace?.tool_calls ?? [];

	return (
		<div className={styles.panel}>
			<Stepper
				steps={STEPS}
				currentStepId={stepper.stepId}
				outcome={stepper.outcome}
			/>

			<section>
				<h2 className={styles.title}>{findingTitle(story.finding)}</h2>
				<p className={styles.summaryText}>{story.finding.summary}</p>
				{story.finding.reasoning ? (
					<p className={styles.reasoning}>{story.finding.reasoning}</p>
				) : null}
				<a
					className={styles.sourceLink}
					href={story.finding.original_link}
					target='_blank'
					rel='noreferrer'
				>
					Read the original article
					<Icon name='externalLink' size={11} strokeWidth={2.5} />
				</a>
			</section>

			{story.status === 'pending' && (
				<div>
					<Button
						onClick={() => selectOne.mutate([storyId])}
						isLoading={selectOne.isPending}
					>
						Research this story
					</Button>
				</div>
			)}

			{isRefetchError &&
				(story.status === 'researching' || story.status === 'synthesizing') && (
					<div className={styles.offline}>
						<p role='alert'>Couldn't reach the server.</p>
						<Button
							size='sm'
							variant='secondary'
							onClick={() => refetch()}
							isLoading={isFetching}
						>
							Try again
						</Button>
					</div>
				)}

			{story.status === 'researching' && !isRefetchError && (
				<ResearchTrail
					toolCalls={toolCalls}
					live
					seconds={story.research_seconds}
					since={dataUpdatedAt}
				/>
			)}

			{story.status === 'failed' && (
				<div>
					<p role='alert'>{story.error}</p>
					<p className={styles.failedFor}>
						<ElapsedTime
							prefix='Ran for'
							seconds={
								story.research_brief
									? story.synthesis_seconds
									: story.research_seconds
							}
						/>
					</p>
					<Button onClick={() => retry.mutate()} isLoading={retry.isPending}>
						Retry
					</Button>
				</div>
			)}

			{story.status === 'research_ready' && story.research_brief && (
				<>
					<section>
						<h3>Background</h3>
						<p>{story.research_brief.background}</p>
					</section>

					<section>
						<h3>Key facts</h3>
						<ul>
							{story.research_brief.key_facts.map((fact, i) => (
								<li key={i}>{fact}</li>
							))}
						</ul>
					</section>

					<section>
						<h3>Open questions</h3>
						<ul>
							{story.research_brief.open_questions.map((q, i) => (
								<li key={i}>{q}</li>
							))}
						</ul>
					</section>

					{story.research_brief.fact_check_flags.length > 0 && (
						<section>
							<h3>Fact-check flags</h3>
							{story.research_brief.fact_check_flags.map((flag, i) => (
								<div key={i} className={styles.flag}>
									<Icon
										name='warning'
										size={15}
										strokeWidth={2.5}
										className={styles.flagIcon}
									/>
									<span>{flag}</span>
								</div>
							))}
						</section>
					)}

					<section>
						<h3>Sources</h3>
						{story.research_brief.sources.map((source) => (
							<div key={source.url} className={styles.sourceRow}>
								<span>{source.url}</span>
								<Badge
									tone={source.fetch_status === 'ok' ? 'success' : 'warning'}
								>
									{source.fetch_status}
								</Badge>
							</div>
						))}
					</section>

					<ResearchTrail
						toolCalls={toolCalls}
						seconds={story.research_seconds}
					/>

					<section>
						<div className={styles.scoreRow}>
							{story.research_evaluation && (
								<>
									<Badge
										tone={scoreTone(story.research_evaluation.overall_score)}
									>
										{story.research_evaluation.overall_score.toFixed(1)}/5
									</Badge>
									<Button
										variant='ghost'
										size='sm'
										aria-expanded={scorecardOpen}
										onClick={() => setScorecardOpen((v) => !v)}
									>
										{scorecardOpen
											? 'Hide scorecard'
											: 'Show scorecard details'}
									</Button>
								</>
							)}
							<Button
								variant='ghost'
								size='sm'
								onClick={() => reevaluate.mutate()}
								isLoading={reevaluate.isPending}
							>
								{story.research_evaluation ? 'Re-evaluate' : 'Evaluate'}
							</Button>
						</div>
						{reevaluate.isError && (
							<p role='alert'>
								{reevaluate.error instanceof ApiError &&
								typeof reevaluate.error.detail === 'string'
									? reevaluate.error.detail
									: "Couldn't evaluate the brief. Try again."}
							</p>
						)}
						{story.research_evaluation && scorecardOpen && (
							<ul className={styles.reveal}>
								{story.research_evaluation.scores.map((s) => (
									<li key={s.criterion}>
										<strong>{s.criterion}</strong>: {s.score}/5 — {s.reasoning}
									</li>
								))}
							</ul>
						)}
					</section>

					<div className={styles.actions}>
						<Button
							onClick={() => approve.mutate()}
							isLoading={approve.isPending}
						>
							Write draft
						</Button>
					</div>
				</>
			)}

			{story.status === 'synthesizing' && !isRefetchError && (
				<ProgressLine
					messages={SYNTHESIZING_MESSAGES}
					trailing={
						<ElapsedTime
							seconds={story.synthesis_seconds}
							running
							since={dataUpdatedAt}
						/>
					}
				/>
			)}

			{(story.status === 'draft_ready' || story.status === 'approved') &&
				story.article_draft && (
					<DraftSection
						runId={runId}
						storyId={storyId}
						story={story}
						draft={story.article_draft}
						onDirtyChange={onDirtyChange}
					/>
				)}

			{story.status === 'rejected' && (
				<div className={styles.rejectedNote} role='status'>
					<span>
						<strong>Rejected</strong> at the{' '}
						{story.article_draft ? 'draft' : 'research'} stage.
					</span>
					<Button
						variant='secondary'
						size='sm'
						onClick={() => reconsider.mutate()}
						isLoading={reconsider.isPending}
					>
						Reconsider
					</Button>
				</div>
			)}
		</div>
	);
}

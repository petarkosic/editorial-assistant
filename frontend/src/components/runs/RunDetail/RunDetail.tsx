import { useState } from 'react';
import { useNavigate, useParams } from 'react-router';
import { ApiError } from '../../../api/types';
import { useDeleteRun, useRun, useSelectStories } from '../../../queries/runs';
import { NotFound } from '../../NotFound/NotFound';
import {
	Badge,
	Button,
	Dialog,
	ElapsedTime,
	Icon,
	ProgressLine,
} from '../../ui';
import { formatDuration } from '../../../lib/formatDuration';
import { SCOUTING_MESSAGES } from '../../../lib/progressMessages';
import { findingTitle, runLabel, scoreTone, statusTone } from '../run-helpers';
import { StoryPanel } from '../StoryPanel/StoryPanel';
import styles from './RunDetail.module.css';

export function RunDetail() {
	const { id } = useParams<{ id: string }>();
	return <RunDetailForRun key={id} id={id} />;
}

function RunDetailForRun({ id }: { id: string | undefined }) {
	const {
		data: run,
		isLoading,
		error,
		dataUpdatedAt,
		isRefetchError,
		isFetching,
		refetch,
	} = useRun(id);
	const deleteRun = useDeleteRun();
	const selectStories = useSelectStories(id!);
	const navigate = useNavigate();
	const [scoreOpen, setScoreOpen] = useState(false);
	const [selectedIds, setSelectedIds] = useState<Set<string>>(new Set());
	const [selectedStoryId, setSelectedStoryId] = useState<string | null>(null);
	const [hasUnsavedEdits, setHasUnsavedEdits] = useState(false);
	// Where the user was heading when we stopped them to ask about unsaved edits.
	const [pendingSwitch, setPendingSwitch] = useState<{
		to: string | null;
	} | null>(null);

	if (isLoading)
		return (
			<p role='status' className={styles.status}>
				Loading run…
			</p>
		);
	// Only when there is no run to show: a refetch that fails (or 404s right after
	// this run was deleted) keeps the last good data on screen.
	if (!run && error instanceof ApiError && error.status === 404)
		return <NotFound compact />;
	if (!run)
		return (
			<p role='alert' className={styles.status}>
				Could not load this run.
			</p>
		);

	const analysed = run.scout_report?.analyzed_articles ?? 0;
	const found = run.stories.length;
	const evaluation = run.scout_evaluation;

	const handleDelete = async () => {
		await deleteRun.mutateAsync(run.id);
		navigate('/runs');
	};

	function toggleSelected(storyId: string) {
		setSelectedIds((prev) => {
			const next = new Set(prev);
			if (next.has(storyId)) next.delete(storyId);
			else next.add(storyId);
			return next;
		});
	}

	function requestSelectStory(to: string | null) {
		if (to === selectedStoryId) return;

		if (hasUnsavedEdits) {
			setPendingSwitch({ to });
			return;
		}

		setSelectedStoryId(to);
	}

	function discardEditsAndSwitch() {
		setHasUnsavedEdits(false);
		setSelectedStoryId(pendingSwitch?.to ?? null);
		setPendingSwitch(null);
	}

	return (
		<div className={styles.page}>
			<div className={styles.header}>
				<h1>{runLabel(run)}</h1>
				<Badge tone={statusTone(run.status)}>{run.status}</Badge>
			</div>

			{run.status === 'scouting' ? (
				isRefetchError ? (
					<div className={styles.offline}>
						<p role='alert' className={styles.alert}>
							Couldn't reach the server.
						</p>
						<Button
							size='sm'
							variant='secondary'
							onClick={() => refetch()}
							isLoading={isFetching}
						>
							Try again
						</Button>
					</div>
				) : (
					<div className={styles.status}>
						<ProgressLine
							messages={SCOUTING_MESSAGES}
							trailing={
								<ElapsedTime
									seconds={run.scout_seconds}
									running
									since={dataUpdatedAt}
								/>
							}
						/>
					</div>
				)
			) : null}
			{run.status === 'failed' && run.error ? (
				<p role='alert' className={styles.alert}>
					Scout failed: {run.error}
				</p>
			) : null}

			{run.status === 'failed' ? null : (
				<p className={styles.summary}>
					Analysed {analysed} {analysed === 1 ? 'article' : 'articles'} ·{' '}
					{found} {found === 1 ? 'story' : 'stories'} found
					{run.status !== 'scouting' && run.scout_seconds != null
						? ` · Scouted in ${formatDuration(run.scout_seconds)}`
						: null}
				</p>
			)}

			{evaluation ? (
				<div className={styles.qualityBlock}>
					<button
						type='button'
						className={styles.scoreToggle}
						aria-expanded={scoreOpen}
						onClick={() => setScoreOpen((v) => !v)}
					>
						<span>Scout quality</span>
						<Badge tone={scoreTone(evaluation.overall_score)}>
							{evaluation.overall_score.toFixed(1)}/5
						</Badge>
						<Icon
							name='chevronDown'
							size={14}
							strokeWidth={2.5}
							className={styles.chevron}
							data-open={scoreOpen}
						/>
					</button>
					{scoreOpen ? (
						<div className={styles.scorecard}>
							<p className={styles.scorecardIntro}>
								Judges the scout's filtering across all {analysed} analysed
								articles, including which it correctly kept or excluded — its
								reasoning may reference articles that aren't in the story list
								below.
							</p>
							<ul>
								{evaluation.scores.map((s) => (
									<li key={s.criterion}>
										<strong>{s.criterion}</strong>: {s.score}/5 — {s.reasoning}
									</li>
								))}
							</ul>
							{evaluation.strengths.length > 0 ? (
								<p>
									<strong>Strengths:</strong> {evaluation.strengths.join('; ')}
								</p>
							) : null}
							{evaluation.weaknesses.length > 0 ? (
								<p>
									<strong>Weaknesses:</strong>{' '}
									{evaluation.weaknesses.join('; ')}
								</p>
							) : null}
							{evaluation.suggestions ? (
								<p>
									<strong>Suggestions:</strong> {evaluation.suggestions}
								</p>
							) : null}
						</div>
					) : null}
				</div>
			) : null}

			{run.status === 'scouting' ? null : found === 0 ? (
				<div className={styles.empty}>
					<p>
						{run.status === 'failed'
							? 'Nothing to review for a failed run.'
							: 'No important stories in this run.'}
					</p>
					<Button
						variant='danger'
						onClick={handleDelete}
						isLoading={deleteRun.isPending}
					>
						Delete run
					</Button>
				</div>
			) : (
				<div
					className={styles.layout}
					data-has-selection={selectedStoryId ? 'true' : 'false'}
				>
					<div className={styles.storiesPane}>
						{run.stories.some((s) => s.status === 'pending') ? (
							<div className={styles.bulkBar}>
								<span className={styles.bulkCount}>
									<strong>{selectedIds.size}</strong> selected
								</span>
								<Button
									size='sm'
									disabled={selectedIds.size === 0 || selectStories.isPending}
									isLoading={selectStories.isPending}
									onClick={() =>
										selectStories.mutate([...selectedIds], {
											onSuccess: () => setSelectedIds(new Set()),
										})
									}
								>
									Research {selectedIds.size} selected
								</Button>
							</div>
						) : null}

						<ul className={styles.stories}>
							{run.stories.map((story) => (
								<li key={story.id} className={styles.storyRow}>
									{story.status === 'pending' ? (
										<input
											type='checkbox'
											className={styles.checkbox}
											aria-label={findingTitle(story.finding)}
											checked={selectedIds.has(story.id)}
											onChange={() => toggleSelected(story.id)}
										/>
									) : (
										<span
											className={styles.checkboxSpacer}
											aria-hidden='true'
										/>
									)}
									<button
										type='button'
										className={styles.storyButton}
										data-active={story.id === selectedStoryId}
										onClick={() => requestSelectStory(story.id)}
									>
										<span
											className={styles.storyTitle}
											data-rejected={story.status === 'rejected'}
										>
											{findingTitle(story.finding)}
										</span>
										<Badge tone={statusTone(story.status)}>
											{story.status}
										</Badge>
									</button>
								</li>
							))}
						</ul>
					</div>

					<aside className={styles.rightPanel}>
						{selectedStoryId ? (
							<>
								<button
									type='button'
									className={styles.backButton}
									onClick={() => requestSelectStory(null)}
								>
									<Icon name='chevronLeft' size={18} strokeWidth={2.2} />
									Stories
								</button>
								<StoryPanel
									key={selectedStoryId}
									runId={id!}
									storyId={selectedStoryId}
									onDirtyChange={setHasUnsavedEdits}
								/>
							</>
						) : (
							<p className={styles.pickHint}>Select a story to review it.</p>
						)}
					</aside>
				</div>
			)}

			<Dialog
				open={pendingSwitch !== null}
				onOpenChange={(open) => {
					if (!open) setPendingSwitch(null);
				}}
				title='Discard your changes?'
				description='You have unsaved edits to this draft. If you switch stories now, they will be lost.'
			>
				<div className={styles.confirmActions}>
					<Button variant='secondary' onClick={() => setPendingSwitch(null)}>
						Keep editing
					</Button>
					<Button variant='danger' onClick={discardEditsAndSwitch}>
						Discard changes
					</Button>
				</div>
			</Dialog>
		</div>
	);
}

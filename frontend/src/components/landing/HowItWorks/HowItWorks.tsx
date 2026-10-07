import { STEPS } from '../content';
import { Container } from '../Container/Container';
import { InfoCard, InfoCardGrid } from '../InfoCard/InfoCard';
import { SectionHeading } from '../SectionHeading/SectionHeading';
import { StepVisual } from '../Visuals/StepVisual';
import styles from './HowItWorks.module.css';

export function HowItWorks() {
	return (
		<section id='how' className={styles.how}>
			<Container>
				<SectionHeading eyebrow='How it works'>
					Three agents.
					<br />
					Two approval gates.
					<br />
					One draft you can trust.
				</SectionHeading>
				<InfoCardGrid>
					{STEPS.map((step, i) => (
						<InfoCard
							key={step.id}
							visual={<StepVisual id={step.id} />}
							watermark={i + 1}
							watermarkKind='number'
							title={step.title}
							body={step.body}
							tag={step.tag}
						/>
					))}
				</InfoCardGrid>
			</Container>
		</section>
	);
}

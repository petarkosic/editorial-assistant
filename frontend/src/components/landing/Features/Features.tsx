import { Icon } from '../../ui';
import { FEATURES } from '../content';
import { Container } from '../Container/Container';
import { InfoCard, InfoCardGrid } from '../InfoCard/InfoCard';
import { SectionHeading } from '../SectionHeading/SectionHeading';
import { FeatureVisual } from '../Visuals/FeatureVisual';
import styles from './Features.module.css';

export function Features() {
	return (
		<Container as='section' id='features' className={styles.features}>
			<SectionHeading eyebrow='Built for trust'>
				AI does the legwork.
				<br />
				You keep the byline.
			</SectionHeading>
			<InfoCardGrid>
				{FEATURES.map((feature) => (
					<InfoCard
						key={feature.id}
						surface='white'
						visual={<FeatureVisual id={feature.id} />}
						watermark={
							<Icon name={feature.icon} size={120} strokeWidth={1.25} />
						}
						watermarkKind='icon'
						title={feature.title}
						body={feature.body}
					/>
				))}
			</InfoCardGrid>
		</Container>
	);
}

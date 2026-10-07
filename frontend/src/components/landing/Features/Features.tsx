import { FEATURES } from '../content';
import { Container } from '../Container/Container';
import { InfoCard, InfoCardGrid } from '../InfoCard/InfoCard';
import { SectionHeading } from '../SectionHeading/SectionHeading';
import { FeatureVisual } from '../Visuals/FeatureVisual';
import styles from './Features.module.css';

function IconWatermark({ paths }: { paths: string[] }) {
	return (
		<svg
			width='120'
			height='120'
			viewBox='0 0 24 24'
			fill='none'
			stroke='currentColor'
			strokeWidth='1.25'
			strokeLinecap='round'
			strokeLinejoin='round'
		>
			{paths.map((d) => (
				<path key={d} d={d} />
			))}
		</svg>
	);
}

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
						watermark={<IconWatermark paths={feature.icon} />}
						watermarkKind='icon'
						title={feature.title}
						body={feature.body}
					/>
				))}
			</InfoCardGrid>
		</Container>
	);
}

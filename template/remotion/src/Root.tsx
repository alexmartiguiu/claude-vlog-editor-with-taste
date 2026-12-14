import {Composition} from 'remotion';
import {Vlog} from './Vlog';
import timeline from './timeline.json';

export const Root = () => (
  <Composition id="Vlog" component={Vlog} durationInFrames={timeline.durationInFrames} fps={timeline.fps} width={timeline.width} height={timeline.height} />
);

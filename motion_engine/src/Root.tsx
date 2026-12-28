import React from 'react';
import {Composition} from 'remotion';
import {QuizPhysicsShort} from './QuizPhysicsShort';
import {QuizOnlyShort} from './QuizOnlyShort';
import {PhysicsOnlyShort} from './PhysicsOnlyShort';

export const RemotionRoot: React.FC = () => {
  return (
    <>
      <Composition
        id="QuizOnlyShort"
        component={QuizOnlyShort}
        durationInFrames={900}
        fps={30}
        width={1080}
        height={1920}
      />
      <Composition
        id="PhysicsOnlyShort"
        component={PhysicsOnlyShort}
        durationInFrames={900}
        fps={30}
        width={1080}
        height={1920}
      />
      <Composition
        id="QuizPhysicsShort"
        component={QuizPhysicsShort}
        durationInFrames={900}
        fps={30}
        width={1080}
        height={1920}
      />
    </>
  );
};

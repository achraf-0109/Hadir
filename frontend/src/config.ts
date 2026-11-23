import { StudentProfile, ScenePositionPreset, CycleTarget } from './types';
import achrafImg from './assets/achraf.png';
import abdelkrimiImg from './assets/abdelkrimi.png';

/**
 * Predefined scene positions ensuring the entire face, portrait, and brackets
 * remain completely visible with ample margins inside the left scene.
 */
export const SCENE_POSITIONS: Record<string, ScenePositionPreset> = {
  upperLeft: {
    id: 'upper-left',
    label: 'Upper Left',
    faceSceneCoords: { x: 0.32, y: 0.33 }
  },
  centerRight: {
    id: 'center-right',
    label: 'Center Right',
    faceSceneCoords: { x: 0.68, y: 0.48 }
  },
  lowerCenter: {
    id: 'lower-center',
    label: 'Lower Center',
    faceSceneCoords: { x: 0.48, y: 0.66 }
  }
};

/**
 * Student configurations with customized face centers and focus box sizes.
 * These coordinates ensure brackets land precisely on the face even with differing crops.
 */
export const STUDENTS: StudentProfile[] = [
  {
    id: 'achraf',
    name: 'Achraf E.',
    studentId: 'STU-9204',
    department: 'Software Engineering',
    image: achrafImg,
    // Face center within the 500x500 portrait
    faceCenter: { x: 0.51, y: 0.42 },
    focusBoxSize: { width: 140, height: 160 },
    confidence: 99.8,
    checkInTime: '08:31 AM',
    statusText: 'Verified • Present'
  },
  {
    id: 'abdelkrimi',
    name: 'Abdelkrim I.',
    studentId: 'STU-8419',
    department: 'Artificial Intelligence',
    image: abdelkrimiImg,
    // Face center within the 500x500 portrait
    faceCenter: { x: 0.49, y: 0.44 },
    focusBoxSize: { width: 144, height: 164 },
    confidence: 99.6,
    checkInTime: '08:33 AM',
    statusText: 'Verified • Present'
  }
];

/**
 * Ordered cycle targets: cycling through different students at different positions.
 * Cycle 0: Achraf at Upper Left
 * Cycle 1: Abdelkrim at Center Right
 * Cycle 2: Achraf at Lower Center
 * Cycle 3: Abdelkrim at Upper Left
 */
export const CYCLE_TARGETS: CycleTarget[] = [
  {
    student: STUDENTS[0],
    position: SCENE_POSITIONS.upperLeft
  },
  {
    student: STUDENTS[1],
    position: SCENE_POSITIONS.centerRight
  },
  {
    student: STUDENTS[0],
    position: SCENE_POSITIONS.lowerCenter
  },
  {
    student: STUDENTS[1],
    position: SCENE_POSITIONS.upperLeft
  }
];

/**
 * Timeline constants matching specifications:
 * - 7s total cycle
 * - 5s open (1s open & lock, 3s hold, 1s close)
 * - 2s closed (reposition student under dense smoke)
 */
export const TIMELINE = {
  CYCLE_DURATION_MS: 7000,
  OPENING_END_MS: 1000,
  HOLD_END_MS: 4000,
  CLOSING_END_MS: 5000,
  SWAP_AT_MS: 5200 // Swap target safely while smoke is 100% opaque
};

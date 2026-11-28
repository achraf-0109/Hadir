import React, { useState } from 'react';
import Lanyard from './Lanyard-TS';
import { STUDENTS } from '../config';

const TEAM_ROLES: Record<string, string> = {
  achraf: 'Project Manager',
  abdelkrimi: 'Model Training Engineer',
  abdallah: 'Data Processing Engineer',
  amine: 'Evaluation Engineer',
  mazyouni: 'Frontend Engineer',
};

const TEAM_DESCRIPTIONS: Record<string, string> = {
  achraf: "Achraf	Coordinates Hadir’s development from student enrollment to classroom check-in. He sets milestones, assigns tasks, and helps the team bring the recognition pipeline, backend server, and UI together.",
  abdelkrimi: "Abdelkrimi	Builds the face-recognition pipeline using a pretrained model. He converts enrollment photos into reference vectors and configures how Hadir compares a live face with those references to identify a student.",
  abdallah: "Abdallah Prepares the student photo dataset. He checks image quality, removes duplicates, detects and crops faces with MTCNN, Embeds photos and store them in embeddings librairy and separates enrollment photos from those reserved for evaluation.",
  mazyouni: "	Builds Hadir’s interface, from the landing page to the camera check-in screen. He makes sure students can tell when attendance is recorded or when they need to try again.",
  amine: "Tests Hadir with enrolled students and unfamiliar faces. He measures how often it accepts the wrong person or rejects an enrolled student, then uses those results to help select the recognition threshold."
};

export const TeamSection: React.FC = () => {
  const [index, setIndex] = useState(0);
  const total = STUDENTS.length;
  const member = STUDENTS[index];
  const role = TEAM_ROLES[member.id] || member.department;
  const description = TEAM_DESCRIPTIONS[member.id] || `Membre de l'équipe Hadir, spécialisé en ${member.department}.`;

  const next = () => setIndex((i) => (i + 1) % total);

  return (
    <section className="hadir-team-section" id="team" aria-labelledby="team-heading">
      <div className="hadir-team-block">
        <div className="hadir-team-header">
          <div className="hadir-about-badge">
            <span className="hadir-badge-dot" aria-hidden="true" />
            <span>THE TEAM</span>
          </div>
          <h2 id="team-heading" className="hadir-section-headline">
            MEET THE <span className="hadir-highlight-orange">TEAM</span>
          </h2>
          <p className="hadir-team-subtitle">
            Click on member card to reveal the next team's hero
          </p>
        </div>

        <div className="hadir-team-layout">
          <div className="hadir-team-card-side">
            <div className="hadir-team-lanyard-canvas">
              <Lanyard
                frontImage={member.image}
                backImage={member.image}
                cardColor="#0D0F14"
                strapColor="#1a1a1a"
                metal="graphite"
                finish="glossy"
                anchor="center"
                size={0.66}
                strapLength={0.42}
                gravity={1}
                damping={0.55}
                elasticity={0.45}
                breeze={0.25}
                onCardClick={next}
              />
            </div>
            <div className="hadir-team-member-index hadir-team-index-below">{String(index + 1).padStart(2, '0')} / {String(total).padStart(2, '0')}</div>
          </div>

          <div className="hadir-team-detail-side">
            <div className="hadir-team-member-index">Profil équipe</div>
            <h3 className="hadir-team-member-name">{member.name}</h3>
            <p className="hadir-team-member-role">{role}</p>
            <div className="hadir-team-member-desc-container">
              <p className="hadir-team-member-desc">{description}</p>
            </div>
          </div>
        </div>
      </div>
    </section>
  );
};

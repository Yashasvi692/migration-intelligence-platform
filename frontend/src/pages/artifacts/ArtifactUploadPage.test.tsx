import { render, screen } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { describe, it, expect } from 'vitest';
import ArtifactUploadPage from './ArtifactUploadPage';

describe('ArtifactUploadPage', () => {
  it('renders upload heading', () => {
    render(
      <MemoryRouter>
        <ArtifactUploadPage />
      </MemoryRouter>
    );
    expect(screen.getByText('Upload Artifacts')).toBeInTheDocument();
  });

  it('renders drop zone', () => {
    render(
      <MemoryRouter>
        <ArtifactUploadPage />
      </MemoryRouter>
    );
    expect(screen.getByText(/Drag and drop files here/)).toBeInTheDocument();
  });
});

import { useState, useRef } from 'react';
import { useNavigate } from 'react-router-dom';

export default function ArtifactUploadPage() {
  const navigate = useNavigate();
  const inputRef = useRef<HTMLInputElement>(null);
  const [dragOver, setDragOver] = useState(false);
  const [files, setFiles] = useState<File[]>([]);
  const [uploading, setUploading] = useState(false);

  const addFiles = (list: FileList) => {
    setFiles((prev) => [...prev, ...Array.from(list)]);
  };

  const handleDrop = (e: React.DragEvent) => {
    e.preventDefault();
    setDragOver(false);
    if (e.dataTransfer.files.length) addFiles(e.dataTransfer.files);
  };

  const handleChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    if (e.target.files?.length) addFiles(e.target.files);
  };

  const removeFile = (i: number) => setFiles((prev) => prev.filter((_, idx) => idx !== i));

  const handleUpload = async () => {
    setUploading(true);
    await new Promise((r) => setTimeout(r, 1000));
    setUploading(false);
    setFiles([]);
  };

  return (
    <div className="artifact-upload-page">
      <header className="page-header">
        <div>
          <button
            className="btn btn-secondary"
            onClick={() => navigate('/projects')}
            aria-label="Back to projects"
          >
            &larr; Back
          </button>
          <h2>Upload Artifacts</h2>
        </div>
      </header>

      <div
        className={`drop-zone ${dragOver ? 'drag-over' : ''}`}
        onDragOver={(e) => {
          e.preventDefault();
          setDragOver(true);
        }}
        onDragLeave={() => setDragOver(false)}
        onDrop={handleDrop}
        onClick={() => inputRef.current?.click()}
        role="button"
        tabIndex={0}
        aria-label="File upload drop zone"
        onKeyDown={(e) => (e.key === 'Enter' || e.key === ' ') && inputRef.current?.click()}
      >
        <input
          ref={inputRef}
          type="file"
          multiple
          onChange={handleChange}
          hidden
          aria-hidden="true"
        />
        <p>Drag and drop files here, or click to select</p>
        <p className="drop-hint">Supported: .py .java .js .ts .xml .yaml .json .properties</p>
      </div>

      {files.length > 0 && (
        <div className="file-list">
          <h3>
            {files.length} file{files.length !== 1 ? 's' : ''} selected
          </h3>
          <ul>
            {files.map((f, i) => (
              <li key={i} className="file-item">
                <span>
                  {f.name} ({(f.size / 1024).toFixed(1)} KB)
                </span>
                <button
                  className="btn btn-secondary"
                  onClick={() => removeFile(i)}
                  aria-label={`Remove ${f.name}`}
                >
                  Remove
                </button>
              </li>
            ))}
          </ul>
          <button className="btn btn-primary" onClick={handleUpload} disabled={uploading}>
            {uploading ? 'Uploading...' : 'Upload Files'}
          </button>
        </div>
      )}
    </div>
  );
}

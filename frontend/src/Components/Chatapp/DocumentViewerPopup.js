import React, { useState, useEffect } from 'react';
import DocumentViewerEditor from '../DocumentViewerEditor/DocumentViewerEditor';
import './DocumentViewerPopup.css';

const DocumentViewerPopup = ({ open, onClose, pdfUrl, isTranscript = false }) => {
  const [documentData, setDocumentData] = useState(null);
  const [isEditMode, setIsEditMode] = useState(false);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);

  useEffect(() => {
    if (open && pdfUrl) {
      fetchDocumentContent();
    }
  }, [open, pdfUrl]);

  const extractDocumentId = (url) => {
    // Extract document ID from PDF URL
    // Example: http://localhost:5000/pdf/a32397aa2c3c35f4ed3f2ac57f021f6eaa4bf4b1a33999cf812e31593f5ba954
    const match = url.match(/\/pdf\/([a-f0-9]+)/i);
    return match ? match[1] : null;
  };

  const fetchDocumentContent = async () => {
    setLoading(true);
    setError(null);
    
    try {
      const documentId = extractDocumentId(pdfUrl);
      
      if (!documentId) {
        throw new Error('Invalid PDF URL - could not extract document ID');
      }

      const response = await fetch('http://4.236.187.45:5001/api/content', {
        method: 'GET',
        headers: {
          'Content-Type': 'application/json',
        },
        // body: JSON.stringify({ documentId }),
      });

      if (!response.ok) {
        throw new Error('Failed to fetch document content');
      }

      const data = await response.json();
      
      // Wrap the content in a proper TipTap document structure
      const formattedData = {
        type: "doc",
        content: data.content || data
      };
      
      setDocumentData(formattedData);
    } catch (err) {
      setError(err.message);
      console.error('Error fetching document:', err);
    } finally {
      setLoading(false);
    }
  };

  const handleDocumentChange = (data) => {
    setDocumentData(data.json);
  };

  const handleEditClick = () => {
    setIsEditMode(!isEditMode);
  };

  const handleClose = () => {
    setIsEditMode(false);
    setDocumentData(null);
    setError(null);
    onClose();
  };

  const handleRegenerate = () => {
    // Add regenerate logic here
    console.log('Regenerate RCM clicked');
    fetchDocumentContent(); // Re-fetch the document
  };

  if (!open) return null;

  return (
    <div className="document-modal-overlay">
      <div className="document-modal-content">
        <div className="document-modal-header">
          <div className="document-name">Document</div>
          <div className="header-actions">
            <button 
              className="btn edit-btn" 
              onClick={handleEditClick}
              disabled={loading || error}
            >
              {isEditMode ? 'Save Draft' : 'Edit'}
            </button>

            <button 
              className="btn regenerate-btn" 
              disabled={isEditMode || loading || error}
              onClick={handleRegenerate}
            >
              Regenerate RCM
            </button>

            <button className="close-btn" onClick={handleClose}>✖</button>
          </div>
        </div>

        {/* <div className="document-modal-body">
          <div className="left-panel">
            {pdfUrl ? (
              <iframe
                src={pdfUrl}
                title="PDF Viewer"
                className="pdf-iframe"
                allow="fullscreen"
                style={{
                  border: 'none',
                  width: '100%',
                  height: '100%',
                  minHeight: '400px',
                  display: 'block'
                }}
              />
            ) : (
              <div className="no-pdf">No PDF available</div>
            )}
          </div>

          <div className="right-panel">
            {loading && <div className="loading-message">Loading document...</div>}
            {error && <div className="error-message">Error: {error}</div>}
            {documentData && !loading && !error && (
              <DocumentViewerEditor
                json={documentData}
                editable={isEditMode}
                onChange={handleDocumentChange}
              />
            )}
          </div>
        </div> */}

<div className="document-modal-body">
  <div className="left-panel">
    <div className="panel-header">Transcript</div>
    {pdfUrl ? (
      <iframe
        src={pdfUrl}
        title="PDF Viewer"
        className="pdf-iframe"
        allow="fullscreen"
      />
    ) : (
      <div className="no-pdf">No PDF available</div>
    )}
  </div>

  <div className="right-panel">
    <div className="panel-header">Process Note</div>
    <div className="panel-content">
      {loading && <div className="loading-message">Loading document...</div>}
      {error && <div className="error-message">Error: {error}</div>}
      {documentData && !loading && !error && (
        <DocumentViewerEditor
          json={documentData}
          editable={isEditMode}
          onChange={handleDocumentChange}
        />
      )}
    </div>
  </div>
</div>
      </div>
    </div>
  );
};

export default DocumentViewerPopup;
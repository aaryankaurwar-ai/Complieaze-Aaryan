import { useEditor, EditorContent } from "@tiptap/react";
import StarterKit from "@tiptap/starter-kit";
import { useEffect } from "react";
import "./DocumentViewerEditor.css";

const DocumentViewerEditor = ({ json, editable = false, onChange }) => {
  const editor = useEditor({
    extensions: [StarterKit],
    content: json,
    editable,
    onUpdate: ({ editor }) => {
      const updatedJSON = editor.getJSON();
      const updatedHTML = editor.getHTML();

      onChange?.({
        json: updatedJSON,
        html: updatedHTML,
      });
    },
  });

  useEffect(() => {
    if (editor) {
      editor.setEditable(editable);
    }
  }, [editable, editor]);

  if (!editor) {
    return null;
  }

  return (
    <div className="document-viewer-editor">
      <EditorContent editor={editor} />
    </div>
  );
};

export default DocumentViewerEditor;
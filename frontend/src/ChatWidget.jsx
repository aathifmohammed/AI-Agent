import { useState } from "react";
import "./ChatWidget.css";

const API_BASE = "http://localhost:8000";

export default function ChatWidget() {
    const [msgs, setMsgs] = useState(
        [{role: "bot", text: "Hello! I can chat with you now, or you can upload a PDF to ask questions about it."}]
    );

    const [text, setText] = useState("");
    const [pdf, setPdf] = useState(null);
    const [uploadStatus, setUploadStatus] = useState("");

    async function uploadPdf() {
        if (!pdf) {
            setUploadStatus("Please choose a PDF first.");
            return;
        }

        setUploadStatus("Uploading & ingesting...");

        const formData = new FormData();
        formData.append("file", pdf);

        try {
            const res = await fetch(`${API_BASE}/upload`, {
                method: "POST",
                body: formData,
            });

            const data = await res.json();
            if (!res.ok) {
                setUploadStatus(`Upload failed: ${data.detail || "Unknown error"}`);
                return;
            }

            setUploadStatus(`✅ Uploaded & ingested (${data.chunks} chunks). You can chat now.`);
            setMsgs((m) => [
                ...m,
                { role: "bot", text: "PDF ingested. Ask your questions now." },
            ]);
        } catch (err) {
            setUploadStatus(`Upload error: ${String(err)}`);
        }
    }

    async function send() {
        const msg = text.trim();
        if (!msg) return;

        setMsgs((m) => [...m, { role: "user", text: msg }]);
        setText("");

        try {
            const res = await fetch(`${API_BASE}/chat`, {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({ message: msg }),
            });

            const data = await res.json();
            if (!res.ok) {
                setMsgs((m) => [...m, { role: "bot", text: `Error: ${data.detail || "Server error"}` }]);
                return;
            }

            setMsgs((m) => [...m, { role: "bot", text: data.answer }]);
        } catch (err) {
            setMsgs((m) => [...m, { role: "bot", text: `Fetch error: ${String(err)}` }]);
        }
    }

    return (
        <div className="chat-widget">
            <div className="chat-container">
                <div className="upload-area">
                    <input
                        type="file"
                        accept="application/pdf"
                        onChange={(e) => setPdf(e.target.files?.[0] || null)}
                        className="file-input"
                        id="pdf-upload"
                    />
                    <label htmlFor="pdf-upload" className="file-label">
                        {pdf ? pdf.name : "Choose PDF"}
                    </label>
                    <button onClick={uploadPdf} className="upload-button">
                        Upload PDF
                    </button>
                    {uploadStatus && <div className="upload-status">{uploadStatus}</div>}
                </div>

                <div className="messages-box">
                    {msgs.map((m, i) => (
                        <div key={i} className={`message ${m.role}`}>
                            <div className="message-bubble">
                                <span className="role-label">{m.role}</span>
                                <p className="message-text">{m.text}</p>
                            </div>
                        </div>
                    ))}
                </div>

                <div className="input-area">
                    <input
                        className="message-input"
                        value={text}
                        onChange={(e) => setText(e.target.value)}
                        placeholder="Type your question..."
                        onKeyDown={(e) => (e.key === "Enter" ? send() : null)}
                    />
                    <button onClick={send} className="send-button">
                        <span>Send</span>
                        <span className="icon">→</span>
                    </button>
                </div>
            </div>
        </div>
    );
}
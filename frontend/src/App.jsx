import ChatWidget from "./ChatWidget";
import "./App.css";

export default function App() {
  return(
    <div className="app-container">
      <div className="stars"></div>
      <div className="glow-bg"></div>
      
      <div className="content">
        <div className="header">
          <h1 className="title">RAG AI Assistant</h1>
        </div>
        <ChatWidget />
      </div>
    </div>
  );
}
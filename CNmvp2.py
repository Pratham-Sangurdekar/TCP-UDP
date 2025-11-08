import socket
import threading
import streamlit as st
import time
import matplotlib.pyplot as plt

# ===============================
# STREAMLIT UI CONFIG
# ===============================
st.set_page_config(page_title="LAN Chat", page_icon="💬", layout="wide")
st.title("💬 Local Network Chat (TCP/UDP)")

# Persistent session storage
if "messages" not in st.session_state:
    st.session_state.messages = []
if "stats" not in st.session_state:
    st.session_state.stats = {"timestamps": [], "latency": []}
if "running" not in st.session_state:
    st.session_state.running = False

# ===============================
# SIDEBAR CONFIG
# ===============================
st.sidebar.header("⚙️ Connection Settings")
username = st.sidebar.text_input("Your Name", value="User")
protocol = st.sidebar.radio("Protocol", ["TCP", "UDP"])
local_ip = socket.gethostbyname(socket.gethostname())
st.sidebar.info(f"📶 Your IP: {local_ip}")
listen_port = st.sidebar.number_input("Listening Port", 5000, 65535, 5001)
peer_ip = st.sidebar.text_input("Peer IP Address")
peer_port = st.sidebar.number_input("Peer Port", 5000, 65535, 5001)

# ===============================
# CHAT FUNCTIONS
# ===============================
def tcp_server():
    srv = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    srv.bind((local_ip, listen_port))
    srv.listen(1)
    conn, addr = srv.accept()
    while st.session_state.running:
        try:
            data = conn.recv(1024)
            if not data:
                break
            recv_time = time.time()
            msg, send_time = data.decode().rsplit("|", 1)
            latency = recv_time - float(send_time)
            st.session_state.stats["timestamps"].append(recv_time)
            st.session_state.stats["latency"].append(latency * 1000)
            st.session_state.messages.append((addr[0], msg))
        except:
            break
    conn.close()

def udp_server():
    srv = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    srv.bind((local_ip, listen_port))
    while st.session_state.running:
        try:
            data, addr = srv.recvfrom(1024)
            recv_time = time.time()
            msg, send_time = data.decode().rsplit("|", 1)
            latency = recv_time - float(send_time)
            st.session_state.stats["timestamps"].append(recv_time)
            st.session_state.stats["latency"].append(latency * 1000)
            st.session_state.messages.append((addr[0], msg))
        except:
            break
    srv.close()

def start_server():
    st.session_state.running = True
    thread = threading.Thread(target=tcp_server if protocol == "TCP" else udp_server, daemon=True)
    thread.start()

def stop_server():
    st.session_state.running = False

# ===============================
# CLIENT SEND MESSAGE
# ===============================
def send_message(message):
    timestamp = str(time.time())
    msg = f"{username}: {message}|{timestamp}"
    if protocol == "TCP":
        try:
            sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            sock.connect((peer_ip, int(peer_port)))
            sock.sendall(msg.encode())
            sock.close()
        except Exception as e:
            st.error(f"TCP send error: {e}")
    else:
        try:
            sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            sock.sendto(msg.encode(), (peer_ip, int(peer_port)))
            sock.close()
        except Exception as e:
            st.error(f"UDP send error: {e}")

# ===============================
# MAIN CHAT UI
# ===============================
col1, col2 = st.columns([2, 1])
with col1:
    if not st.session_state.running:
        if st.button("Start Chat Server 🟢"):
            start_server()
    else:
        if st.button("Stop Server 🔴"):
            stop_server()

    chat_message = st.text_input("Type a message and press Enter:")
    if chat_message:
        st.session_state.messages.append(("You", chat_message))
        send_message(chat_message)
        st.experimental_rerun()

    st.markdown("### 🗨️ Chat Messages")
    for sender, msg in st.session_state.messages[-20:]:
        st.write(f"**{sender}:** {msg}")

with col2:
    st.markdown("### 📊 Network Stats")
    if len(st.session_state.stats["timestamps"]) > 0:
        fig, ax = plt.subplots()
        ax.plot(st.session_state.stats["timestamps"], st.session_state.stats["latency"], marker="o")
        ax.set_title("Message Latency (ms)")
        ax.set_xlabel("Time")
        ax.set_ylabel("Latency (ms)")
        st.pyplot(fig)
    else:
        st.info("No stats yet — start chatting!")

st.sidebar.caption("Run this app on two devices connected to the same WiFi and use each other's IPs.")
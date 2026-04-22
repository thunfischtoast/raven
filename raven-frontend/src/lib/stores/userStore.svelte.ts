export interface User {
    name: string;
}

let currentUser = $state<User | null>(null);

// Load user from localStorage on initialization
if (typeof window !== "undefined") {
    const savedUser = localStorage.getItem("currentUser");
    if (savedUser) {
        try {
            currentUser = JSON.parse(savedUser);
        } catch (e) {
            console.error("Failed to parse saved user:", e);
        }
    }
}

export function getUser() {
    return currentUser;
}

export function setUser(name: string) {
    const user = { name };
    currentUser = user;
    if (typeof window !== "undefined") {
        localStorage.setItem("currentUser", JSON.stringify(user));
    }
}

export function clearUser() {
    currentUser = null;
    if (typeof window !== "undefined") {
        localStorage.removeItem("currentUser");
    }
}

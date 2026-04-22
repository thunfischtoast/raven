<script lang="ts">
    import { onMount } from "svelte";
    import { getUser, setUser } from "./stores/userStore.svelte";

    let showModal = $state(false);
    let newUserName = $state("");

    let currentUser = $derived(getUser());

    onMount(() => {
        // Listen for custom event to open user modal
        const handleOpenUserModal = () => {
            openSetUserModal();
        };

        document.addEventListener("openUserModal", handleOpenUserModal);

        return () => {
            document.removeEventListener("openUserModal", handleOpenUserModal);
        };
    });

    function openSetUserModal() {
        newUserName = currentUser?.name || "";
        showModal = true;

        // Use setTimeout to ensure DOM is updated before showing modal
        setTimeout(() => {
            const modal = document.getElementById("set-user-modal");
            if (modal && window.UIkit) {
                window.UIkit.modal(modal).show();
            }
        }, 0);
    }

    function closeSetUserModal() {
        const modal = document.getElementById("set-user-modal");
        if (modal && window.UIkit) {
            window.UIkit.modal(modal).hide();
        }
        showModal = false;
    }

    function handleSetUser() {
        if (newUserName.trim()) {
            setUser(newUserName.trim());
            closeSetUserModal();
            newUserName = "";
        }
    }
</script>

<div class="uk-navbar-item" style="margin-right: 10px;">
    {#if currentUser}
        <div class="uk-flex uk-flex-middle">
            <span class="uk-text-small uk-margin-small-right">
                User: <strong>{currentUser.name}</strong>
            </span>
            <button
                class="uk-button uk-button-small uk-button-default uk-margin-small-right"
                onclick={openSetUserModal}
            >
                Change
            </button>
        </div>
    {:else}
        <div class="uk-flex uk-flex-middle">
            <span class="uk-text-warning uk-text-small uk-margin-small-right">
                ⚠️ No user set
            </span>
            <button class="uk-button uk-button-small uk-button-primary" onclick={openSetUserModal}>
                Set User
            </button>
        </div>
    {/if}
</div>

<!-- Modal for setting user -->
{#if showModal}
    <div id="set-user-modal" class="uk-modal uk-open" style="display: block;" uk-modal>
        <div class="uk-modal-dialog">
            <button
                class="uk-modal-close-default"
                type="button"
                uk-close
                onclick={closeSetUserModal}
                aria-label="Close modal"
            ></button>
            <div class="uk-modal-header">
                <h2 class="uk-modal-title">Set User Name</h2>
            </div>
            <div class="uk-modal-body">
                <form
                    onsubmit={(e) => {
                        e.preventDefault();
                        handleSetUser();
                    }}
                >
                    <div class="uk-margin">
                        <label class="uk-form-label" for="username">User Name:</label>
                        <input
                            class="uk-input"
                            type="text"
                            id="username"
                            bind:value={newUserName}
                            placeholder="Enter your name"
                            required
                        />
                    </div>
                </form>
            </div>
            <div class="uk-modal-footer uk-text-right">
                <button
                    class="uk-button uk-button-default uk-margin-small-right"
                    type="button"
                    onclick={closeSetUserModal}
                >
                    Cancel
                </button>
                <button
                    class="uk-button uk-button-primary"
                    type="button"
                    onclick={handleSetUser}
                    disabled={!newUserName.trim()}
                >
                    Set User
                </button>
            </div>
        </div>
    </div>
{/if}

<style>
    .uk-modal-backdrop {
        background: rgba(0, 0, 0, 0.6);
    }
</style>

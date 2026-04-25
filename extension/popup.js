// Load saved user data when popup opens
document.addEventListener('DOMContentLoaded', async () => {
  const result = await chrome.storage.local.get(['height', 'weight', 'fitPreference']);

  if (result.height) {
    document.getElementById('height').value = result.height;
  }
  if (result.weight) {
    document.getElementById('weight').value = result.weight;
  }
  if (result.fitPreference) {
    document.getElementById('fitPreference').value = result.fitPreference;
  }
});

// Handle form submission
document.getElementById('userForm').addEventListener('submit', async (e) => {
  e.preventDefault();

  const height = parseFloat(document.getElementById('height').value);
  const weight = parseFloat(document.getElementById('weight').value);
  const fitPreference = document.getElementById('fitPreference').value;

  // Validate inputs
  if (height < 100 || height > 250) {
    showStatus('Please enter a valid height (100-250 cm)', 'error');
    return;
  }

  if (weight < 30 || weight > 200) {
    showStatus('Please enter a valid weight (30-200 kg)', 'error');
    return;
  }

  try {
    // Save to Chrome storage
    await chrome.storage.local.set({
      height,
      weight,
      fitPreference
    });

    showStatus('Settings saved successfully!', 'success');

    // Notify content script to refresh
    const [tab] = await chrome.tabs.query({ active: true, currentWindow: true });
    if (tab?.id) {
      chrome.tabs.sendMessage(tab.id, {
        action: 'userDataUpdated',
        data: { height, weight, fitPreference }
      }).catch(() => {
        // Ignore errors if content script is not loaded
      });
    }

  } catch (error) {
    showStatus('Failed to save settings. Please try again.', 'error');
    console.error('Error saving settings:', error);
  }
});

function showStatus(message, type) {
  const statusDiv = document.getElementById('status');
  statusDiv.textContent = message;
  statusDiv.className = `status ${type}`;

  // Auto-hide success message after 3 seconds
  if (type === 'success') {
    setTimeout(() => {
      statusDiv.style.display = 'none';
    }, 3000);
  }
}

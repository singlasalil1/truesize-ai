// Background service worker for TrueSize extension

// Install event
chrome.runtime.onInstalled.addListener((details) => {
  if (details.reason === 'install') {
    console.log('[TrueSize] Extension installed');

    // Open welcome page or show notification
    chrome.tabs.create({
      url: chrome.runtime.getURL('popup.html')
    });
  } else if (details.reason === 'update') {
    console.log('[TrueSize] Extension updated');
  }
});

// Listen for extension icon clicks (optional - can be used for future features)
chrome.action.onClicked.addListener((tab) => {
  console.log('[TrueSize] Extension icon clicked on tab:', tab.id);
});

// Message handler for communication between content scripts and popup
chrome.runtime.onMessage.addListener((message, sender, sendResponse) => {
  console.log('[TrueSize] Message received:', message);

  if (message.action === 'checkBackendStatus') {
    // Could add backend health check here
    fetch('http://localhost:8000/')
      .then(response => response.json())
      .then(data => {
        sendResponse({ status: 'online', data });
      })
      .catch(error => {
        sendResponse({ status: 'offline', error: error.message });
      });

    return true; // Keep channel open for async response
  }

  return false;
});

// Keep service worker alive (optional)
chrome.alarms.create('keepAlive', { periodInMinutes: 1 });

chrome.alarms.onAlarm.addListener((alarm) => {
  if (alarm.name === 'keepAlive') {
    console.log('[TrueSize] Service worker keepAlive ping');
  }
});

console.log('[TrueSize] Background service worker loaded');

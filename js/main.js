// add header and footer to each page

// init all the objects needed //
let client;
let thisPage = location.href.split("/").slice(-1)[0];
if (thisPage == "")
{
	thisPage = "index";
}
// end - init all the objects needed //

// run this method on page load 
onPageLoad();

// the function to run on page load to build dynamic components that does not change often or not render in SEO lookups
function onPageLoad()
{
	// code for IE7+, Firefox, Chrome, Opera, Safari
	if (window.XMLHttpRequest)
	{
		client = new XMLHttpRequest();
	}
	else // code for IE6, IE5
	{
		client = new ActiveXObject("Microsoft.XMLHTTP");
	}
	
	// perform all the preparation actions needed  //
	// pre-rendered pages already contain the header and footer, so only fetch them when they are empty
	if (isEmptyContainer("header"))
	{
		loadHeader();
	}
	if (isEmptyContainer("footer"))
	{
		loadFooter();
	}
	wireMobileMenuButton();
	activeMenuLink();
	markCurrentPageLink();
	watchKeyboardClickables();
	manageCollapsible();
	
	// cite alerts 
	document.getElementById("alert-close-btn").onclick = function(){
		var div = this.parentElement;
		div.style.opacity = "0";
	} 
}

// true when the element is missing or has no child elements yet
function isEmptyContainer(elementId)
{
	var element = document.getElementById(elementId);
	return element != null && element.children.length == 0;
}

// open and close the mobile menu (hamburger button, click outside, Escape)
function setMobileMenuOpen(open, moveFocus)
{
	var menu = document.getElementById("mobile-menu");
	var background = document.getElementById("mobile-menu-bg");
	var hamburger = document.getElementById("hamburger-btn");
	if (!menu || !background)
	{
		return;
	}
	menu.style.marginLeft = open ? "0px" : "-320px";
	background.style.marginLeft = open ? "0px" : "100%";
	menu.inert = !open; // a closed menu sits off-screen; keep it out of the keyboard order
	if (hamburger)
	{
		hamburger.setAttribute("aria-expanded", open ? "true" : "false");
	}
	if (open && moveFocus)
	{
		var first = menu.querySelector("input, a[href], button");
		if (first)
		{
			first.focus();
		}
	}
	else if (!open && hamburger && menu.contains(document.activeElement))
	{
		hamburger.focus();
	}
}

function wireMobileMenuButton()
{
	var menu = document.getElementById("mobile-menu");
	if (menu)
	{
		menu.inert = true;
	}
	var hamburger = document.getElementById("hamburger-btn");
	if (!hamburger)
	{
		return;
	}
	hamburger.addEventListener("click", function (event)
	{
		event.preventDefault();
		event.stopPropagation();
		setMobileMenuOpen(true, event.detail === 0); // detail 0: opened from the keyboard
	});
}

document.addEventListener("keydown", function (event)
{
	var menu = document.getElementById("mobile-menu");
	if (event.key === "Escape" && menu && !menu.inert)
	{
		setMobileMenuOpen(false);
	}
});

// load the HTML of the header from the right file and put in the right location
function loadHeader()
{	
	client.onreadystatechange  = HeaderHandler;
	client.open("GET", "/components/header.html", false);
	client.send();
}

function HeaderHandler() 
{
	if (this.readyState == 4 && this.status == 200 && this.responseText != null)
	{
		document.getElementById("header").innerHTML = this.responseText;
	}
}

// load the HTML of the header from the right file and put in the right location
function loadFooter()
{		
	client.onreadystatechange  = FooterHandler;
	client.open("GET", "/components/footer.html", false);
	client.send();
}

function FooterHandler() 
{
	if (this.readyState == 4 && this.status == 200 && this.responseText != null)
	{
		document.getElementById("footer").innerHTML = this.responseText;
	}
}

// mark the right menu link as active
function activeMenuLink()
{
	$('.menu a').each(function() 
	{
		if ($(this).attr('id') == thisPage)
		{
			$(this).addClass('active'); 
		}
	});
}

// tell screen readers which menu link is the current page
function markCurrentPageLink()
{
	var path = location.pathname == "/" ? "/index.html" : location.pathname;
	var links = document.querySelectorAll("#header a[href]");
	for (var i = 0; i < links.length; i++)
	{
		if (links[i].getAttribute("href") == path)
		{
			links[i].setAttribute("aria-current", "page");
		}
	}
}

// Some controls on the site are plain elements with a click handler (Read more, the info
// icon, filter and reset links, Cite, collapsible sections). Give them a button role and a
// place in the keyboard order, and let Enter / Space press them, including the ones the page
// scripts add later.
var KEYBOARD_CLICKABLE = ".collapse-button, .collapsing-section-title, #mobile-icon, .item-detail-mobile, "
	+ "#filter-btn, #reset-btn, .academic-papers-order-filter-wrapper, .cite-btn, .closebtn";

function makeKeyboardClickable(root)
{
	if (!root || !root.querySelectorAll)
	{
		return;
	}
	var elements = Array.prototype.slice.call(root.querySelectorAll(KEYBOARD_CLICKABLE));
	if (root.matches && root.matches(KEYBOARD_CLICKABLE))
	{
		elements.push(root);
	}
	for (var i = 0; i < elements.length; i++)
	{
		var element = elements[i];
		if (element.tagName == "BUTTON" || (element.tagName == "A" && element.hasAttribute("href")))
		{
			continue;
		}
		if (!element.hasAttribute("role"))
		{
			element.setAttribute("role", "button");
		}
		if (!element.hasAttribute("tabindex"))
		{
			element.setAttribute("tabindex", "0");
		}
		if (element.classList.contains("closebtn") && !element.hasAttribute("aria-label"))
		{
			element.setAttribute("aria-label", "Close");
		}
	}
}

function watchKeyboardClickables()
{
	makeKeyboardClickable(document);
	if (window.MutationObserver)
	{
		new MutationObserver(function (mutations)
		{
			for (var i = 0; i < mutations.length; i++)
			{
				for (var j = 0; j < mutations[i].addedNodes.length; j++)
				{
					makeKeyboardClickable(mutations[i].addedNodes[j]);
				}
			}
		}).observe(document.documentElement, { childList: true, subtree: true });
	}
}

document.addEventListener("keydown", function (event)
{
	if (event.key != "Enter" && event.key != " ")
	{
		return;
	}
	var target = event.target;
	var role = target && target.getAttribute ? target.getAttribute("role") : null;
	if ((role == "button" || role == "tab") && target.tagName != "BUTTON" && !(target.tagName == "A" && target.hasAttribute("href")))
	{
		event.preventDefault();
		target.click();
	}
});

// manage collapsible
// taken from w3school: https://www.w3schools.com/howto/howto_js_collapsible.asp
function manageCollapsible() {
	var coll = document.getElementsByClassName("collapsible");
	var i;

	for (i = 0; i < coll.length; i++) {
		coll[i].addEventListener("click", function() {
			for (let j = 0; j < coll.length; j++) {
				// close all other active menus
				if(this == coll[j]) { // skip the current menu
					continue;
				} else {
					// check if the menu is active
					if(coll[j].classList.contains("active")) {
						// toggle the active class and close the menu
						coll[j].classList.toggle("active");
						var content = $(coll[j]).find("div")[0];
						content.style.maxHeight = null;
						content.style.opacity = null;
					}
				}
			}

			// expand the current menu
			this.classList.toggle("active");
			var content = $(this).find("div")[0];
			if (content.style.maxHeight){
				content.style.maxHeight = null;
			} else {
				content.style.maxHeight = content.scrollHeight + "px";
			}

			// change opacity of the menu
			if (content.style.opacity) {
				content.style.opacity = null;
			} else {
				content.style.opacity = 1;
			}
			
		});
	}
}

// close header mobile menu on click outside the menu
document.getElementById("mobile-menu-bg").onclick = function() { 
	setMobileMenuOpen(false);
};

document.getElementById('mobile-menu').onclick = function(e) { 
	e.stopPropagation();
};

function gotoIndex()
{
	var width = Math.max(
    document.body.scrollWidth,
    document.documentElement.scrollWidth,
    document.body.offsetWidth,
    document.documentElement.offsetWidth,
    document.documentElement.clientWidth);
	
	if (width > 850) // TODO: fix magic number
	{
		window.location.replace("/");
	}
}

function copy_cite(input_holder_id)
{
	var copyText = document.getElementById(input_holder_id).value;
	navigator.clipboard.writeText(copyText).then(function() {
	  console.log('Async: Copying to clipboard was successful!');
	}, function(err) {
	  console.error('Async: Could not copy text: ', err);
	});
	
	// show alert
	var alertDiv = document.getElementById("alert-close-btn").parentElement;
	document.getElementById("cite-alert").innerHTML = "Copied: " + copyText;
	alertDiv.style.opacity = "1";
	alertDiv.style.zIndex = "999999";
	setTimeout(function()
	{ 
		alertDiv.style.opacity = "0"; 
		alertDiv.style.zIndex = "-999999";
	}, 2500);
}


/* help functions */

// TODO: duplicated of pageRender method - delete later
function loadJSON(callback) 
{   
	var xobj = new XMLHttpRequest();
	xobj.overrideMimeType("application/json");
	xobj.open('GET', 'my_data.json', true); // Replace 'my_data' with the path to your file
	xobj.onreadystatechange = function () 
	{
		if (xobj.readyState == 4 && xobj.status == "200") 
		{
			// Required use of an anonymous callback as .open will NOT return a value but simply returns undefined in asynchronous mode
			callback(xobj.responseText);
		}
	};
	xobj.send(null);  
}

// cookie related functions // 

function setCookie(cname, cvalue, exdays)
{
	var d = new Date();
	d.setTime(d.getTime() + (exdays * 8640000)); // 24 * 60 * 60 * 1000 = 8640000
	var expires = "expires=" + d.toUTCString();
	document.cookie = cname + "=" + cvalue + ";" + expires + ";path=/";
}

function getCookie(cname)
{
	var name = cname + "=";
	var ca = document.cookie.split(';');
	for(var i = 0; i < ca.length; i++) 
	{
		var c = ca[i];
		while (c.charAt(0) == ' ') 
		{
			c = c.substring(1);
		}
		if (c.indexOf(name) == 0) 
		{
			return c.substring(name.length, c.length);
		}
	}
	return "";
}

function insertGetParamToUrl(key, value) 
{
    key = encodeURIComponent(key);
    value = encodeURIComponent(value);

    // kvp looks like ['key1=value1', 'key2=value2', ...]
    var kvp = document.location.search.substr(1).split('&');
    let i=0;

    for(; i<kvp.length; i++){
        if (kvp[i].startsWith(key + '=')) {
            let pair = kvp[i].split('=');
            pair[1] = value;
            kvp[i] = pair.join('=');
            break;
        }
    }

    if(i >= kvp.length){
        kvp[kvp.length] = [key,value].join('=');
    }

    // can return this or...
    let params = kvp.join('&');

    // reload page with new params
	history.pushState(null, null, "?" + params);
}

function removeAlertsPanels()
{
    for(var i = 1; i <= 2; i++)
	{
		document.getElementById("alert-panel-" + i).style.display = "none";
    }
}

function passkey() {
    // Get the URL from the hidden input field
    let url = document.getElementById('passkey_path').value;

    // Get the passkey entered by the user
    const passkey = encodeURIComponent(document.getElementById('passkey').value);

    // Create a URL object for easier manipulation
    const urlObj = new URL(url, window.location.origin);

    // Check if the 'course_password' parameter exists
    if (urlObj.searchParams.has('course_password')) {
        // If it exists, update its value
        urlObj.searchParams.set('course_password', passkey);
    } else {
        // If it doesn't exist, append it
        urlObj.searchParams.append('course_password', passkey);
    }

    // Redirect the user to the new URL
    window.location.href = urlObj.toString();
}

// end - cookie related functions // 

/* end - help functions */
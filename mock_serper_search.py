def mock_serper_search(query):
    """
    A mock function to simulate serper.dev search results for testing and development.
    """
    print(f"(MOCK SERPER) Simulating search for: '{query}'")
    
    # Predefined mock results
    if "why sky is blue" in query.lower():
        return [
            {
                "title": "Why is the Sky Blue? | NASA Space Place",
                "url": "https://spaceplace.nasa.gov/blue-sky/en/",
                "snippet": "Our sky is blue because of something called Rayleigh scattering. This scattering refers to the scattering of electromagnetic radiation (of which light is one form) by particles of a much smaller wavelength. Because blue light travels in shorter, smaller waves, it is scattered more efficiently than other colors."
            },
            {
                "title": "Why Is the Sky Blue? - Scientific American",
                "url": "https://www.scientificamerican.com/article/why-is-the-sky-blue/",
                "snippet": "The short answer is Rayleigh scattering. Sunlight reaches Earth's atmosphere and is scattered in all directions by all the gases and particles in the air. Blue light is scattered more than the other colors because it travels in shorter, smaller waves."
            },
            {
                "title": "Why Is the Sky Blue? - The Library of Congress",
                "url": "https://www.loc.gov/everyday-mysteries/item/why-is-the-sky-blue/",
                "snippet": "Visible light is made up of the colors of the rainbow. Blue light is scattered more than other colors because it travels in shorter, smaller waves. This is why we see a blue sky most of the time."
            }
        ]
    else:
        return [
            {
                "title": f"Mock Result 1 for {query}",
                "url": "https://example.com/mock1",
                "snippet": f"This is a dummy snippet for the first result related to {query}. It contains some relevant information."
            },
            {
                "title": f"Mock Result 2: More info on {query}",
                "url": "https://example.com/mock2",
                "snippet": f"Here's another snippet, providing a bit more context on {query}. This helps in summarization."
            }
        ]
<?php

declare(strict_types=1);

namespace App\Tests\Integration\Module\Shipping;

use App\Module\Shipping\Infrastructure\Mail\TrackingMailListener;
use Symfony\Bundle\FrameworkBundle\Test\KernelTestCase;
use Symfony\Component\HttpKernel\KernelEvents;

final class TrackingMailListenerOrderTest extends KernelTestCase
{
    public function testMailsAreSentAfterTheResponse(): void
    {
        // Arrange
        $dispatcher = self::getContainer()->get('event_dispatcher');

        // Act
        $classes = array_map(
            static fn (array $listener): string => $listener[0]::class,
            $dispatcher->getListeners(KernelEvents::TERMINATE),
        );

        // Assert
        self::assertContains(TrackingMailListener::class, $classes);
    }
}

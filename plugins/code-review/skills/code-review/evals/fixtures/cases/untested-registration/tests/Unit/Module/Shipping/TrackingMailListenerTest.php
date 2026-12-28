<?php

declare(strict_types=1);

namespace App\Tests\Unit\Module\Shipping;

use App\Module\Shipping\Domain\Event\OrderShipped;
use App\Module\Shipping\Domain\Event\TrackingCode;
use App\Module\Shipping\Infrastructure\Mail\TrackingMailListener;
use App\Tests\Fake\RecordingTrackingMailer;
use PHPUnit\Framework\TestCase;

final class TrackingMailListenerTest extends TestCase
{
    public function testAQueuedMailIsSentOnce(): void
    {
        // Arrange
        $mailer = new RecordingTrackingMailer();
        $listener = new TrackingMailListener($mailer);
        $listener->queue(new OrderShipped(orderId: 'order-1', trackingCode: new TrackingCode('TR-1')));

        // Act
        $listener->sendQueued();
        $listener->sendQueued();

        // Assert
        self::assertSame(['order-1'], $mailer->orderIds);
    }
}
